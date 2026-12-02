"""Generate SYNTHETIC SAP AMS incident tickets with known root causes.

Tickets are written the way business users write them: short, often without the message number or
transaction, sometimes with typos. About 12% describe problems that have NO runbook in the knowledge base,
so the copilot's "route to a human" path is tested too. Nothing here is real customer data.

Usage: python data/generate_tickets.py [--n 1200] [--seed 5]
"""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

PHRASES = {
    "KB-FI-01": ["Cannot post vendor invoice in FB60, says posting period {p} {y} is not open",
                 "period not open error when posting journal entry",
                 "unable to post invoice - period closed for company code {cc}",
                 "FB50 posting fails, fiscal period {p} not open"],
    "KB-MM-01": ["MIGO goods receipt fails: posting only possible in periods {y}/{p} and {y}/{p2}",
                 "GR not posting, says MM period is closed",
                 "cannot post goods movement, period error M7053"],
    "KB-MM-02": ["Goods issue failing - deficit of unrestricted use stock for material {m}",
                 "cant issue material {m} to production order, not enough stock error",
                 "MIGO 261 error deficit of stock in storage location {sl}",
                 "stock shows in MMBE but goods issue says deficit"],
    "KB-FI-02": ["Journal entry won't save, balance in transaction currency error",
                 "F5702 balance not zero when posting",
                 "debit and credit not matching, cannot post document"],
    "KB-CO-01": ["Expense posting asks for cost center, account requires assignment to CO object",
                 "KI235 error when posting to GL {gl}",
                 "cost centre missing error on journal entry"],
    "KB-SD-01": ["Sales order {so} shows pricing error, mandatory condition PR00 missing",
                 "no price coming in sales order for material {m}",
                 "VA01 order incomplete - pricing error",
                 "price not determined for customer {cu}"],
    "KB-SD-02": ["Delivery not getting created, order {so} blocked for credit",
                 "credit limit exceeded for customer {cu}, please release order",
                 "order on credit hold, urgent shipment today"],
    "KB-SEC-01": ["You are not authorized to use transaction {tc}",
                  "access denied when opening {tc}, need access urgently",
                  "no authorization error, new joiner cannot run reports",
                  "authorization check failed for plant {pl}"],
    "KB-BASIS-01": ["Nightly background job {job} cancelled",
                    "scheduled batch job did not run last night",
                    "job {job} failed in SM37, reports not generated"],
    "KB-BASIS-02": ["Getting short dump when saving document",
                    "runtime error ABAP dump in custom report {job}",
                    "system shows dump screen and program terminated"],
    "KB-INT-01": ["IDoc in status 51, customer order from EDI not created",
                  "interface error: inbound orders not posting",
                  "EDI order failed, application document not posted"],
    "KB-MM-03": ["PO {po} not released, cannot send to vendor",
                 "purchase order stuck in approval, release strategy pending",
                 "PO not printing because it is not released"],
    "KB-SD-03": ["Invoice not printed for billing doc {bd}",
                 "customer did not receive invoice email",
                 "billing output error, print not triggered"],
    "NOVEL": ["Fiori launchpad tile missing after upgrade",
              "need new field added to purchase requisition report",
              "exchange rate wrong on yesterday's documents",
              "warehouse handheld scanner not connecting",
              "request to change vendor bank details",
              "performance very slow in afternoon for all users"],
}
MODULE = {"KB-FI-01": "FI", "KB-FI-02": "FI", "KB-CO-01": "CO", "KB-MM-01": "MM", "KB-MM-02": "MM", "KB-MM-03": "MM",
          "KB-SD-01": "SD", "KB-SD-02": "SD", "KB-SD-03": "SD", "KB-SEC-01": "SEC", "KB-BASIS-01": "BASIS",
          "KB-BASIS-02": "BASIS", "KB-INT-01": "INT", "NOVEL": "OTHER"}
WEIGHTS = {"KB-SEC-01": 14, "KB-MM-02": 11, "KB-SD-01": 10, "KB-FI-01": 9, "KB-INT-01": 8, "KB-SD-02": 7,
           "KB-MM-03": 7, "KB-BASIS-01": 6, "KB-FI-02": 5, "KB-CO-01": 5, "KB-MM-01": 4, "KB-BASIS-02": 3,
           "KB-SD-03": 3, "NOVEL": 12}
BASE_MINUTES = {"user_guidance": 45, "master_data": 120, "config_change": 240, "approval_required": 180, "novel": 300}


def typo(text: str, rng: random.Random) -> str:
    if rng.random() > 0.25 or len(text) < 12:
        return text
    i = rng.randrange(1, len(text) - 2)
    return text[:i] + text[i + 1] + text[i] + text[i + 2:]   # swap two characters


def generate(out: Path, n: int = 1200, seed: int = 5) -> None:
    rng = random.Random(seed)
    import json
    kb = {r["id"]: r for r in json.loads((Path(__file__).parents[1] / "kb" / "runbooks.json").read_text())}
    keys, w = list(WEIGHTS), list(WEIGHTS.values())
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["ticket_id", "text", "module", "root_cause", "change_type", "baseline_minutes"])
        for i in range(1, n + 1):
            rc = rng.choices(keys, w)[0]
            text = rng.choice(PHRASES[rc]).format(
                p=f"{rng.randint(1, 12):03d}", p2=f"{rng.randint(1, 12):03d}", y=2026, cc=rng.choice(["1000", "2000", "3100"]),
                m=f"MAT-{rng.randint(10000, 99999)}", sl=rng.choice(["0001", "0002", "RM01"]), gl=rng.randint(400000, 499999),
                so=rng.randint(10000000, 19999999), cu=f"C{rng.randint(1000, 9999)}", tc=rng.choice(["ME21N", "VA01", "FB60", "MIGO", "VL02N"]),
                pl=rng.choice(["1000", "1100", "2000"]), job=f"Z_{rng.choice(['MRP', 'BILLING', 'STOCK', 'AGING'])}_{rng.randint(1, 9)}",
                po=rng.randint(4500000000, 4500099999), bd=rng.randint(90000000, 90099999))
            ct = kb[rc]["change_type"] if rc in kb else "novel"
            wr.writerow([f"INC{i:06d}", typo(text, rng), MODULE[rc], rc, ct, int(BASE_MINUTES[ct] * rng.uniform(0.6, 1.6))])
    print(f"wrote {n} synthetic tickets to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out", default=str(Path(__file__).parent / "tickets.csv"))
    a = ap.parse_args()
    generate(Path(a.out), a.n, a.seed)
