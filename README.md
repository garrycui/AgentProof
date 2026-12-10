# AgentProof

Measuring and improving the accuracy of AI agent decisions in real business processes.

AgentProof runs one agent against a self-hosted ERPNext instance for a fictional company (Northwind Furniture), then grades the final state of the system, not the agent's own report. It covers three processes: lead qualification, vendor bill 3-way match, and customer support returns.

## Status

Work in progress. Done so far:
- Rule files for three processes (`policies/`)
- Golden set: 81 cases with known correct answers (`golden/`), cross-checked by an independent blind reviewer with 0 disagreements

Next: ERPNext seeding scripts, grader, agent, baseline measurement, behavior stress tests.

## Quick start (local)

1. `infra/start_erpnext.sh` starts ERPNext v16 in Docker (first start about 10 minutes).
2. Run the setup wizard and `infra/setup_erpnext.py` (see comments inside).
3. See `TASKS.md` for what is built and what is next.

## Layout

- `docs/` design and failure-mode register.
- `infra/` ERPNext start and setup scripts (untested end to end).
- `TASKS.md` ordered next steps.
- `policies/` rule files (skills) the agent loads, one per process. First matching rule wins.
- `golden/*-cases.json` machine-readable cases; `golden/GOLDEN-SET-REVIEW.md` human review table.
- `golden/build_golden.py` rebuilds the cases and checks each expected result against a reference implementation of the rules.

## Results

None published yet. Numbers will appear here only after they are measured.
