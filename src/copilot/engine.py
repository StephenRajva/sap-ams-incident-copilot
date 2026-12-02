"""Triage engine: predict the known error behind a ticket, then decide what a human must still do.

Two matchers:
- KBMatcher: cold start. Compares the ticket with each runbook's symptom text (TF-IDF cosine); needs no history.
- HistoryMatcher: learns from resolved tickets (word + character n-grams, robust to typos) and can also learn
  'NONE' = problems with no runbook, so it knows when to step back.

The decision policy keeps humans in charge of anything risky:
  route_to_l2            low confidence or no runbook -> L2 consultant, with the top candidates as context
  suggest_with_approval  runbook found, but the fix is a config change / approval (OB52, credit release, roles)
  suggest_runbook        runbook found and the fix is user guidance or master data: L1 can follow it
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import FeatureUnion, Pipeline

NONE = "NONE"
RISKY = {"config_change", "approval_required"}
ROOT = Path(__file__).resolve().parents[2]


def load_kb(path: Path = ROOT / "kb" / "runbooks.json") -> dict[str, dict]:
    return {r["id"]: r for r in json.loads(path.read_text())}


def _vectorizer() -> FeatureUnion:
    return FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, lowercase=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, lowercase=True)),
    ])


class KBMatcher:
    def __init__(self, kb: dict[str, dict]):
        self.ids = list(kb)
        self.vec = _vectorizer()
        docs = [f"{r['title']} {r['symptoms']} {' '.join(r['tcodes'])}" for r in kb.values()]
        self.kb_matrix = self.vec.fit_transform(docs)

    def scores(self, texts: list[str]) -> np.ndarray:
        return cosine_similarity(self.vec.transform(texts), self.kb_matrix)


class HistoryMatcher:
    def __init__(self) -> None:
        self.model = Pipeline([("features", _vectorizer()), ("clf", LogisticRegression(max_iter=2000, C=4.0))])

    def fit(self, texts: list[str], labels: list[str]) -> "HistoryMatcher":
        self.model.fit(texts, labels)
        return self

    @property
    def classes(self) -> list[str]:
        return list(self.model.classes_)

    def proba(self, texts: list[str]) -> np.ndarray:
        return self.model.predict_proba(texts)


@dataclass
class Triage:
    decision: str
    top_runbook: str | None
    confidence: float
    candidates: list[tuple[str, float]] = field(default_factory=list)
    module: str | None = None
    title: str | None = None
    change_type: str | None = None
    diagnose: list[str] = field(default_factory=list)
    resolve: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return self.__dict__ | {"candidates": [{"id": i, "score": round(s, 3)} for i, s in self.candidates]}


def decide(kb: dict[str, dict], ranked: list[tuple[str, float]], threshold: float) -> Triage:
    """Apply the human-in-the-loop policy to a ranked list of (runbook_id or NONE, score)."""
    candidates = [(i, s) for i, s in ranked if i != NONE][:3]
    top, conf = ranked[0]
    if top == NONE or conf < threshold:
        return Triage("route_to_l2", None, conf, candidates)
    rb = kb[top]
    decision = "suggest_with_approval" if rb["change_type"] in RISKY else "suggest_runbook"
    return Triage(decision, top, conf, candidates, rb["module"], rb["title"], rb["change_type"], rb["diagnose"], rb["resolve"])


class Copilot:
    def __init__(self, kb: dict[str, dict], history: pd.DataFrame | None = None, threshold: float = 0.55):
        self.kb, self.threshold = kb, threshold
        self.kb_matcher = KBMatcher(kb)
        self.history = HistoryMatcher().fit(list(history["text"]), list(history["root_cause"].replace("NOVEL", NONE))) \
            if history is not None else None

    def rank(self, texts: list[str]) -> list[list[tuple[str, float]]]:
        if self.history is None:          # cold start: knowledge base only
            s = self.kb_matcher.scores(texts)
            return [sorted(zip(self.kb_matcher.ids, row), key=lambda x: -x[1]) for row in s]
        p = self.history.proba(texts)
        return [sorted(zip(self.history.classes, row), key=lambda x: -x[1]) for row in p]

    def triage(self, text: str) -> Triage:
        return decide(self.kb, self.rank([text])[0], self.threshold)
