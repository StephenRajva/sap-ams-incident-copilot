# SAP primer: the errors behind the runbooks

| Area | Transaction / message | What it is |
|---|---|---|
| FI | FB60 / FB50 / F-02 | Post vendor invoice / G/L journal entry |
| FI | OB52 | Open and close posting periods (by period variant and account type) |
| FI | F5 702 | "Balance in transaction currency": debits ≠ credits |
| CO | KI 235 | Expense account needs a CO object (cost centre / order); OKB9 = default account assignment |
| MM | MIGO, MMBE | Goods movements; stock overview |
| MM | M7 021 | Stock deficit on goods issue |
| MM | M7 053, MMPV / MMRV | MM period closed; period roll-over / display allowed periods |
| MM | ME23N, ME29N, ME28 | Display PO; release PO (individually / collectively) |
| SD | VA01/VA02, VK11/VK13 | Sales orders; create/display pricing condition records |
| SD | VKM1, UKM_BP | Release credit-blocked documents; S/4HANA credit management master data |
| SD | VF03, VF31 | Display billing document; output from billing documents |
| Security | SU53, SU01, PFCG | Last failed authorization check; user maintenance; role maintenance |
| Basis | SM37, ST22, SM21 | Job overview; ABAP runtime errors (dumps); system log |
| Integration | WE02/WE05, BD87 | IDoc display; reprocess IDocs (status 51 = application document not posted) |
