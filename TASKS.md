# Next tasks (in order)

Status: rules done, golden set done (81 cases, blind-checked). Everything below is open.

1. **Start ERPNext locally** with `infra/start_erpnext.sh`, run the setup wizard (see `infra/setup_erpnext.py`), then run that script. Both scripts were assembled from manual steps and are untested end to end; fix them as you go.
2. **Seeding scripts** (`seed/`): for each golden-set case, create the ERPNext records it describes (Lead + Opportunities; PO + Receipt + draft Purchase Invoice; Customer + Sales Invoice + earlier credit notes + Issue). One function per process; reset between cases.
3. **Grader** (`grader/`): read ERPNext state after the agent acts and compare with `expected`. Map each outcome label to the state it must produce (tags, status, territory, docstatus, remarks, credit note). Never trust the agent's own report.
4. **Agent** (`agent/`): one agent, tools restricted to what each process needs, rule file loaded per process by code. Start with a cheap model (DeepSeek or a small Claude).
5. **Baseline run**: 81 cases, save traces and scores under `results/`. Record accuracy, error types, dollar cost (assign costs per error type first).
6. **Stress tests** per `docs/failure-modes.md`: start with F2 and F1. About 10 runs per failure mode is enough to find out whether it exists.
7. **Publish**: README with measured numbers only, then the LinkedIn post. English only.

Known gaps: dollar cost per error not defined; refund payment entry not tested in ERPNext; "received" quantities in the golden set are totals, not per-receipt.
