# SAP AMS Incident Copilot

![tests](https://github.com/StephenRajva/sap-ams-incident-copilot/actions/workflows/ci.yml/badge.svg)

An AI-assisted triage tool for **SAP Application Management Services (AMS)** teams. Paste an L1/L2 incident ("cannot post invoice, posting period not open") and the copilot:

1. **Matches it to a known-error runbook** (13 common S/4HANA issues across FI, CO, MM, SD, security, Basis and IDoc interfaces), even with typos and no message number.
2. **Gives read-only diagnostic steps first** (e.g. OB52, MMBE, SU53, SM37, WE02), then the fix.
3. **Decides who must act**, keeping humans in charge of anything risky:
   - `suggest_runbook`: user guidance or master data, so L1 can resolve.
   - `suggest_with_approval`: config changes, credit releases and access requests need an approver.
   - `route_to_l2`: low confidence or no runbook; hand over with the top candidates as context.

It has a Python backend (scikit-learn, standard-library JSON API) and a TypeScript web UI.

![UI](docs/ui-screenshot.png)

**Author:** Stephen Raj V.A. · [LinkedIn](https://linkedin.com/in/stephenrajva)

> **Data note.** The 1,200 tickets in `data/tickets.csv` are **synthetic**, generated from user-style templates with typos, and ~12% describe problems that have no runbook. Transaction codes and message numbers are standard SAP ones; the runbooks are generic guidance, not any client's procedures.

## Quick start
```bash
pip install -r requirements.txt
python data/generate_tickets.py                 # recreate synthetic tickets
PYTHONPATH=src python -m copilot.evaluate       # metrics + reports/
PYTHONPATH=src python -m copilot.api --port 8000   # open http://localhost:8000
curl -s localhost:8000/api/triage -d '{"text":"IDoc status 51, EDI order not created"}'
pytest -q                                       # 10 tests
cd web && npx tsc -p tsconfig.json              # rebuild the TypeScript UI
```

## Results on held-out synthetic tickets ([`reports/evaluation.md`](reports/evaluation.md))
| Metric | Cold start (runbooks only) | With ticket history |
|---|---|---|
| Tickets given a suggestion | 92.2% | 88.1% |
| Precision when suggesting | 91.9% | 100% |
| No-runbook tickets correctly routed to L2 | 66.7% | 100% |
| Estimated handling effort saved* | 35.5% | 37.1% |

\*Assumes a correct suggestion halves handling time and a wrong one adds 10 minutes; validate in a pilot. Template-generated text makes accuracy optimistic.

**Why two modes?** A new AMS client has runbooks but no labelled history (*cold start*). The KB matcher works on day one but sometimes guesses on new problems. Once resolved tickets accumulate, the history model also learns what *doesn't* have a runbook and stops guessing. The threshold is a business decision: see `reports/threshold_tradeoff.png`.

## How it works
```
ticket text ──► TF-IDF (word + character n-grams, typo-robust)
                 ├─ cold start: cosine similarity to runbook symptoms
                 └─ with history: logistic regression incl. a NONE class
             ──► confidence ≥ threshold? ──no──► route_to_l2 (+ top-3 candidates)
                         │yes
                         ▼
              runbook change_type ∈ {config_change, approval_required}? ─► suggest_with_approval
                                                                 else ─► suggest_runbook
```

## Layout
```
kb/runbooks.json             13 known-error runbooks (module, symptoms, tcodes, change type, diagnose/resolve steps)
data/generate_tickets.py     synthetic ticket generator
src/copilot/engine.py        matchers + decision policy
src/copilot/evaluate.py      metrics, threshold sweep, effort estimate
src/copilot/api.py           JSON API + static UI (standard library http.server)
web/src/app.ts               TypeScript UI (strict mode), compiled to web/dist/app.js
docs/deployment-runbook.md   how to roll this out with an AMS team: discovery -> shadow mode -> go-live -> adoption
docs/sap-primer.md           the transactions and errors behind each runbook
docs/interview-notes.md      likely questions and answers
```

## License
[MIT](LICENSE)
