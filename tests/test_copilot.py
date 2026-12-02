import json
import threading
import urllib.error
import urllib.request

import pandas as pd
import pytest

from copilot.api import make_handler
from copilot.engine import NONE, ROOT, Copilot, decide, load_kb

KB = load_kb()


def test_knowledge_base_is_well_formed():
    assert len(KB) == 13
    for rb in KB.values():
        assert rb["change_type"] in {"user_guidance", "master_data", "config_change", "approval_required"}
        assert rb["diagnose"] and rb["resolve"] and rb["tcodes"]


def test_policy_keeps_humans_in_charge_of_risky_fixes():
    assert decide(KB, [("KB-MM-02", 0.9)], 0.5).decision == "suggest_runbook"          # user guidance
    assert decide(KB, [("KB-FI-01", 0.9)], 0.5).decision == "suggest_with_approval"    # config change (OB52)
    assert decide(KB, [("KB-SEC-01", 0.9)], 0.5).decision == "suggest_with_approval"   # access needs approval
    assert decide(KB, [("KB-MM-02", 0.4)], 0.5).decision == "route_to_l2"              # low confidence
    assert decide(KB, [(NONE, 0.9), ("KB-MM-02", 0.1)], 0.5).decision == "route_to_l2" # known unknown


@pytest.mark.parametrize("text,expected", [
    ("posting period 012 is not open when posting invoice in FB60", "KB-FI-01"),
    ("deficit of unrestricted use stock on goods issue", "KB-MM-02"),
    ("not authorized for transaction VA01", "KB-SEC-01"),
    ("idoc status 51 inbound order failed", "KB-INT-01"),
    ("sales order blocked, credit limit exceeded", "KB-SD-02"),
])
def test_cold_start_matches_runbooks_without_history(text, expected):
    cop = Copilot(KB, None, threshold=0.1)
    assert cop.rank([text])[0][0][0] == expected


def test_history_model_routes_novel_tickets_and_handles_typos():
    history = pd.read_csv(ROOT / "data" / "tickets.csv")
    cop = Copilot(KB, history)
    assert cop.triage("Fiori launchpad tile missing after upgrade").decision == "route_to_l2"
    t = cop.triage("cant isue material to producton order, not enuogh stock")   # typos
    assert t.top_runbook == "KB-MM-02" and t.decision == "suggest_runbook"


@pytest.fixture(scope="module")
def server():
    from http.server import ThreadingHTTPServer
    cop = Copilot(KB, pd.read_csv(ROOT / "data" / "tickets.csv"))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cop))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _post(url, data: bytes):
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_api_triage_and_errors(server):
    status, body = _post(server + "/api/triage", json.dumps({"text": "PO 4500001234 not released, cannot send to vendor"}).encode())
    assert status == 200 and body["top_runbook"] == "KB-MM-03" and body["decision"] == "suggest_with_approval"
    assert body["diagnose"] and len(body["candidates"]) >= 1
    assert _post(server + "/api/triage", b"not json")[0] == 400
    assert _post(server + "/api/triage", json.dumps({"text": "  "}).encode())[0] == 400
    assert _post(server + "/api/other", b"{}")[0] == 404


def test_api_serves_ui_and_kb(server):
    with urllib.request.urlopen(server + "/", timeout=5) as r:
        assert b"SAP AMS Incident Copilot" in r.read()
    with urllib.request.urlopen(server + "/api/kb", timeout=5) as r:
        assert len(json.loads(r.read())) == 13
    with urllib.request.urlopen(server + "/dist/app.js", timeout=5) as r:
        assert b"/api/triage" in r.read()
