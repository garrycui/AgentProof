# AgentProof: Design

## Outcome

The project ends in two public deliverables, and every step produces evidence for them.

1. **A GitHub repository** with the practice environment, rule files, golden set, grader and results, which a stranger can run from the README.
2. **A LinkedIn post** that tells the story with real numbers: baseline accuracy, what each fix changed, and the failures found along the way.

Working rules:
- **Save evidence as we go.** Scores, traces and failure cases are stored at every step, never reconstructed afterwards.
- **Build the repository to public standards from day one.** Clean structure, reproducible run instructions, no private data or credentials.
- **Use measured numbers only.** No estimates presented as results, no inflated claims.
- **English only for everything public.**

## Problem statement

Companies want AI agents to run routine business decisions, but they cannot trust them yet: nobody can show how often the agent is wrong, or stop its mistakes before they cost money.

AgentProof builds a single agent that makes decisions inside a real business system (ERPNext), plus a test system that measures how often those decisions are right, what each error costs in dollars, and which controls reduce the errors.

**What it proves:** "AI saves time, and here is the evidence it is safe enough to run unattended, with humans only on the risky cases."

## Scope

The lab covers the whole chain from marketing to payment, and it starts with 3 processes: lead qualification, vendor bill 3-way match and customer support returns.

| Step | Decision | Cost of a wrong call | Phase |
|---|---|---|---|
| Marketing leads | Qualify, reject, or route a lead | Wasted sales time, or a lost customer | 1 |
| Sales quotes | Approve a price or discount | Lost margin, broken pricing rules | 2 |
| Orders and inventory | Fulfill, reorder, or hold | Stockouts, or cash tied up in stock | 2 |
| Purchasing and invoices | Pay, hold, or escalate a vendor bill | Duplicate or inflated bills paid | 1 |
| Customer support | Approve, deny or escalate a return or refund | Refunds paid that policy forbids, or good customers refused | 1 |

The fictional company is Northwind Furniture, an office-furniture seller in the US and Canada. Each process gets its own rule file and its own golden set.

## Architecture

Each test case runs through the agent into ERPNext, and the grader compares ERPNext's final state with the expected outcome. The scorecard shows which error types dominate. One lever changes per run, so every improvement can be traced to its cause.

```
rule file (skill) --loads--> Agent <--case input-- Golden set case
                               |
                          tool calls
                               v
                            ERPNext --final state--> Grader <--expected outcome-- Golden set case
                                                       |
                                                  pass / fail
                                                       v
                                                  Scorecard (accuracy, errors, $ cost)
```

## How the golden set was checked

No human has reviewed the expected answers. The owner delegated that judgement to the AI on 2026-12-14. Any published result has to say so.

| Check | Independent of the answer key? | Result |
|---|---|---|
| `golden/build_golden.py` recomputes every answer from the rules in code | Partly: same project, separate logic | 0 mismatches |
| Blind AI reviewer given the rules and inputs | Yes; run once, before the changes below | 0 disagreements |
| Hand-coded solver reading ERPNext through the agent's tools | No: written knowing the answers | 81/81 |
| Audit of each case title against its seeded data (2026-12-14) | No | 3 cases fixed, no answer changed |

The audit fixed L12 (the title described a closed opportunity that was never created), S03 and S24 (titles claimed more than the data tests).

These checks show the answers follow from the written rules. They do not show that the rules are the right business policy: the company is fictional, so its rules are correct by definition.

## Data processing layer: Databricks

Status: designed, not built.

Databricks sits after grading. It processes what runs produce and is never in the decision path: the agent and the grader do not read from it, so it cannot change an accuracy number. The lab still runs and scores without it.

```
ERPNext --state--> Grader --> results/ (JSON, on this machine)
                                 |
                      upload script (pushes files)
                                 v
              Databricks: bronze (raw files) -> silver (one row per case, per tool call)
                          -> gold (accuracy, error types, $ cost per run) -> dashboard
```

| Input | Content | Used for |
|---|---|---|
| ERPNext extracts | Records before and after each case (the run must start saving them) | Explain a failure; count unallowed changes |
| Agent decision logs | Tool calls, tool results, final reply, tokens, model, date | Error analysis; F1 (drift by position) and F2 (false completion) |
| Accuracy metrics | Pass or fail, expected and actual outcome, error type, dollar cost | Compare runs and levers |

Rules:
- **Push, not pull.** ERPNext runs on `localhost`, so Databricks cannot reach it. A local script uploads files.
- **One source of truth.** The local grader decides pass or fail. Gold tables must match the local scorecard exactly, or the upload is wrong.
- **Synthetic data only.** No credentials, `.env` contents or real customer data are uploaded.

### Edition and cost

| | Free Edition | Paid workspace |
|---|---|---|
| Price | No charge | Usage-based; not estimated here |
| Use | Non-commercial only | Commercial use allowed |
| Compute | Serverless only; one 2X-Small SQL warehouse; up to 5 concurrent job tasks | Configurable |
| Limits | Over quota, compute stops for the day (in extreme cases, the month); outbound internet restricted to trusted domains | Per account and plan |
| Support | No SLA | Per contract |

Choice: Free Edition. A pilot with a real business counts as commercial use and would need a paid workspace. Source: [Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations), last updated 2026-11-16, read 2026-12-14.

Setup: a Free Edition account, a Unity Catalog volume for the uploaded files, and a way for the upload script to sign in. The limitations page does not say which tokens or APIs Free Edition offers, so this is the first thing to check. Manual file upload in the web UI is the fallback.

### What it does not give

It does not improve accuracy, and 81 cases do not need it: the local scorecard already answers the baseline questions. It adds an account, a sign-in, an upload script and a second copy of the numbers. Its value is practice with a production-style data stack and history across many runs. It is built after the baseline, and the baseline does not wait for it.

## Build steps

Steps 1-4 build the test system. Steps 5-6 build and improve the agent. Step 7 connects the full chain. Step 8 stress-tests long-run behavior and is the core of the project. Step 9 publishes the repository and the LinkedIn post.

- [x] **1. Set up ERPNext.** ERPNext v16 in Docker (free, self-hosted). Over-billing allowance 2%, same-rate check off, territories Enterprise, West and East.
- [ ] **2. Write the rules.** One rule file per process, fixed order, exact numbers. Drafted for all three; golden set cross-checked by an independent blind reviewer.
- [x] **3. Build the golden set.** 81 cases built (30 / 25 / 26). Checked by code and AI only; see below.
- [ ] **4. Build the grader.** It checks ERPNext's database after the agent acts, not what the agent says it did.
- [ ] **5. Build the agent.** One agent that loads only the rule file (skill) for the current task.
- [ ] **6. Measure the baseline, then improve one lever at a time.** Record accuracy, error types and dollar cost after every change.
- [ ] **7. Connect the chain.** Add quotes, orders and inventory, then measure end-to-end accuracy.
- [ ] **8. Run behavior stress tests.** See `failure-modes.md`. Each test has a metric, and results feed back into step 6.
- [ ] **9. Publish.** GitHub repository and LinkedIn post, English only, with measured numbers from saved evidence.

## Key decisions

| Decision | Choice | Why |
|---|---|---|
| Business system | ERPNext v16, open source | Fully free under one license with no paid tier; one system covers CRM through invoicing, with a built-in receipt and bill flow for 3-way match |
| Agent structure | One agent that loads skills | Fewer handoffs, one trace to debug; split into multiple agents only where a measured problem requires it |
| Context | Code decides what each step sees | Fresh context per case and only structured facts between steps, so old cases cannot bias new ones |
| Grading | Check the system's final state | Agents report success even when the action failed |
| Data processing | Databricks Free Edition, after grading only | Analysis across runs without touching the decision path; not needed for the accuracy numbers |
| Error scoring | Weighted by dollar cost | Paying a wrong bill costs far more than holding a good one |
| Starting scope | 3 processes: sales, finance and customer support | Finish three properly before expanding the chain |
| Rules | Fixed order, exact thresholds | Each case needs exactly one correct answer to measure accuracy |

Multiple agents would win for a reviewer that must judge independently, or for separated permissions (an agent that reads invoices but can never approve payment).

## Improvement levers

The evaluation shows which type of error is happening, and the error type decides the lever. Real fixes usually combine two or three levers, each measured on its own against the golden set.

| Error type seen in evaluation | Lever | Example |
|---|---|---|
| Agent misreads or ignores a rule | Prompt | Clearer rule wording, worked examples |
| Agent gets math or exact checks wrong | Code instead of AI | The 2% price check runs in code |
| Agent lacks a fact or a lookup | Tools | A tool that returns received quantities for a PO |
| Agent is wrong in rare, costly cases | Guardrails | A second check blocks payment or routes it to a human |
| Errors persist after the above | Model or structure | A stronger model, or one big decision split into smaller steps |

## Risks and open questions

**Risks**
- **Wrong answer key.** A mistake in the golden set makes every score wrong. Mitigation: code and AI checks above. No human review, so this risk stays open; read the failed cases of every run for wrong answers.
- **Too clean.** Synthetic rules are cleaner than real ones. Mitigation: add vague rules on purpose later, then move to a real business.
- **Wrong skill loaded.** The agent may pick the wrong rule file or mix rules. Mitigation: test skill selection in the golden set.
- **Context contamination.** An earlier case may bias a later one. Mitigation: run each case alone and after unrelated cases, and compare.
- **Environment stops between sessions.** ERPNext is about a 7.7 GB image and takes roughly 10 minutes to first start. Mitigation: run it on a local machine (32 GB RAM is plenty; idle use is under 1 GB).

**Open questions**
- [ ] Are the 3 rule files and the golden set correct? (no human review; see the checks above)
- [ ] What dollar cost goes with each error type?
- [ ] Which real business could provide a process and data for a pilot?
- [ ] Which agent model to use for the baseline (a cheap model leaves more room to show improvement)?
