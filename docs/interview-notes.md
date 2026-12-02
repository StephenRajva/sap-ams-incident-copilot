# Interview notes

1. **What problem does this solve?** AMS teams spend most L1/L2 time on repeat issues. The copilot finds the known fix in seconds and hands everything else to a person with context.
2. **Why not let the AI fix things directly?** Many fixes change configuration (OB52), credit (VKM1) or access (PFCG). Those need an accountable approver and an audit trail, so the policy forces `suggest_with_approval`.
3. **Cold start vs history?** Day 1 has runbooks but no labels, so similarity matching works but guesses on new problems (67% of novel tickets routed). With history the model learns a NONE class (100% routed).
4. **How do you pick the threshold?** It trades coverage against precision. Start conservative in shadow mode and lower it as precision proves out (see `threshold_tradeoff.png`).
5. **How would you deploy at a customer?** Discovery → runbooks with module leads → shadow mode → assisted go-live → adoption dashboard (`docs/deployment-runbook.md`).
6. **Why is accuracy 100%?** The tickets are synthetic and template-based. Real tickets are messier; that's why shadow mode and weekly precision reviews exist.
7. **What would you add next?** An LLM step to summarise long tickets and draft the user reply (with human review), ServiceNow/Jira connectors, and per-client runbook libraries.
8. **Stack?** Python (scikit-learn, standard-library HTTP API), TypeScript UI in strict mode, pytest, GitHub Actions. I built it with AI coding tools and reviewed and tested the output.
