# Deployment runbook and rollout checklist (AMS team)

## Phase 0: Discovery (week 1)
- [ ] Map the incident flow: channels (email, portal, ServiceNow/Jira), L1 → L2 → L3 hand-offs, SLAs.
- [ ] Export 3–6 months of **resolved** tickets with category, resolution notes and handling time.
- [ ] Interview 2–3 L1 analysts and 1 L2 consultant per module: what are the top 20 repeat issues?
- [ ] Agree the success metrics with the AMS lead (table below).

## Phase 1: Knowledge base (weeks 1–2)
- [ ] Turn the top repeat issues into runbooks (`kb/runbooks.json`): symptoms, tcodes, read-only diagnostics, fix, **change type**.
- [ ] Review every runbook with the module lead. Mark anything that changes configuration, credit or access as `config_change` / `approval_required`.

## Phase 2: Shadow mode (weeks 2–4)
- [ ] Run the copilot on every new ticket, **without showing L1**. Log suggestion vs actual resolution.
- [ ] Weekly: precision by runbook, coverage, misses. Tune the threshold and add runbooks for the misses.
- [ ] Exit criteria: ≥ 90% precision on suggestions for 2 consecutive weeks.

## Phase 3: Assisted go-live
- [ ] Show suggestions to L1 inside the ticket tool, with one-click "helpful / wrong" feedback.
- [ ] `suggest_with_approval` creates an approval task; nothing is changed without the approver.
- [ ] Hypercare: daily 15-minute review with the AMS lead for 2 weeks.

## Adoption dashboard (review weekly)
| Metric | Definition | Target to agree |
|---|---|---|
| Coverage | tickets with a suggestion ÷ all tickets | ↑ |
| Acceptance | suggestions marked helpful ÷ suggestions shown | ≥ 80% |
| Precision | suggestion = final root cause | ≥ 90% |
| L1 resolution rate | tickets closed at L1 ÷ all | ↑ vs baseline |
| MTTR by module | median hours to resolve | ↓ vs baseline |
| Escalation quality | L2 tickets arriving with correct candidates | ↑ |

## Rollback
Turn the suggestions off in the ticket tool; the AMS process continues unchanged. No SAP changes are ever made by the copilot itself.
