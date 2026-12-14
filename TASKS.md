# Next tasks (in order)

Status: rules done, golden set done (81 cases, blind-checked), tasks 1-4 built. Task 5 (baseline run with a model) is next.

1. **[done] Start ERPNext locally** with `infra/start_erpnext.sh`, then `infra/setup_erpnext.py` (runs the setup wizard and verifies the settings). Run end to end from an empty database; output in `results/task1-setup-check.txt`.
2. **[done] Seeding scripts** (`seed/`): for each golden-set case, create the ERPNext records it describes (Lead + Opportunities; PO + Receipt + draft Purchase Invoice; Customer + Sales Invoice + earlier credit notes + Issue). One function per process; reset between cases.
3. **[done] Grader** (`grader/`): read ERPNext state after the agent acts and compare with `expected`. Map each outcome label to the state it must produce (tags, status, territory, docstatus, remarks, credit note). Never trust the agent's own report.
4. **[built, not yet run with a model] Agent** (`agent/`): one agent, tools restricted to what each process needs, rule file loaded per process by code. Start with a cheap model (DeepSeek or a small Claude).
5. **Baseline run**: 81 cases, save traces and scores under `results/`. Record accuracy, error types and dollar cost using `docs/error-costs.md`. Save the ERPNext records before and after each case too.
6. **Databricks data layer** (design in `docs/design.md`): check how a script can sign in to Free Edition, upload `results/`, build bronze, silver and gold tables and one dashboard. Done when gold accuracy and dollar cost match the local scorecard. Optional for the accuracy results; nothing else depends on it.
7. **Stress tests** per `docs/failure-modes.md`: start with F2 and F1. About 10 runs per failure mode is enough to find out whether it exists.
8. **Publish**: README with measured numbers only, then the LinkedIn post. English only.

Known gaps: refund payment entry not tested in ERPNext.
