# AgentProof

Measuring and improving the accuracy of AI agent decisions in real business processes.

AgentProof runs one agent against a self-hosted ERPNext instance for a fictional company (Northwind Furniture), then grades the final state of the system, not the agent's own report. It covers three processes: lead qualification, vendor bill 3-way match, and customer support returns.

## Status

Work in progress. Done so far:
- Rule files for three processes (`policies/`)
- Golden set: 81 cases with known correct answers (`golden/`), checked by code and by a blind AI reviewer, not by a human ([how](docs/design.md#how-the-golden-set-was-checked))

- ERPNext seeding for all 81 cases, read back and confirmed (`seed/`)
- Grader that reads only ERPNext state, tested with 658 wrong outcomes and 81 forbidden changes, none passed (`grader/`, `results/task3-grader-selftest.txt`)
- Agent with per-process tools and a scored runner (`agent/`). Not yet run with a model.

Next: baseline measurement, then behavior stress tests.

## Quick start (local)

Needs Docker, git, Python 3 and Bash (Git Bash on Windows).

1. `bash infra/start_erpnext.sh` starts ERPNext v16 in Docker, on this machine only (`localhost:8080`). The first start pulls the images (the ERPNext image is 7.7 GB on disk), so it takes longer than later starts.
2. `pip install -r requirements.txt`, then `python infra/setup_erpnext.py` runs the setup wizard, applies the settings the rules depend on and verifies them.
3. `python -m seed.verify` seeds all 81 cases and reads them back from ERPNext.
4. `python -m pytest tests` checks the grader, cost model and agent loop (no server needed). `python -m grader.selftest` proves the grader against ERPNext with right and wrong outcomes (about 15 minutes).
5. `python -m agent.run --backend reference` checks the environment with a hand-coded solver, at no cost.
6. `python -m agent.run` runs the agent (Claude Haiku in Claude Code, using your own login: `claude auth login`). `--backend api` calls the API directly with a key in `.env`.

See `TASKS.md` for what is built and what is next.

## Layout

- `docs/` design and failure-mode register.
- `infra/` ERPNext start and setup scripts.
- `seed/` creates each case in ERPNext. `grader/` scores the final state. `agent/` is the agent, its tools and the runner.
- `tests/` unit tests.
- `results/` saved evidence from runs.
- `TASKS.md` ordered next steps.
- `policies/` rule files (skills) the agent loads, one per process. First matching rule wins.
- `golden/*-cases.json` machine-readable cases; `golden/GOLDEN-SET-REVIEW.md` human review table.
- `golden/build_golden.py` rebuilds the cases and checks each expected result against a reference implementation of the rules.

## Results

None published yet. Numbers will appear here only after they are measured.
