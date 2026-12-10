# Notes for Claude Code

- Everything public in this repo is English only. No private data or credentials.
- Run `python3 golden/build_golden.py` after any rule or case change; it must print `MISMATCH: []`.
- Business system: ERPNext v16 via frappe_docker `pwd.yml`. Test setup: Buying Settings "maintain same rate" OFF, Accounts Settings over-billing allowance 2%, Territories Enterprise/West/East.
- Grade by ERPNext final state, never by the agent's report.
- Read `TASKS.md` first for what to do next, then `docs/design.md` and `docs/failure-modes.md` for the why.
- Public repo: never commit tokens, `.env` files or real customer data.
