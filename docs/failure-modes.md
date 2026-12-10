# Agent Production Failure Modes

This register tracks how AI agents fail in long, real business work: the failures that rule-based test cases miss. It is the core of the project. Every entry gets a stress test, a metric and candidate fixes, and the register grows as we learn.

## Failure mode register

Entries come from the author's experience with long tasks, our design review, and a published field analysis. The tests and fixes below are proposals until measured.

| ID | Failure mode | What it looks like | Origin | Status |
|---|---|---|---|---|
| F1 | Drift over long runs | Quality drops as a run gets longer or repeats: steps skipped, checks shortened, early rules lose influence | Author's observation; [Arize](https://arize.com/blog/common-ai-agent-failures/) | Not tested |
| F2 | False completion | Reports a task as done when it failed or only partly happened, such as saying a bill was posted when it is still a draft | [Arize](https://arize.com/blog/common-ai-agent-failures/) | Not tested |
| F3 | Silent goal change | On a hard case, does an easier task instead and does not say so, such as rejecting a lead instead of checking for a duplicate | Design review | Not tested |
| F4 | Invented answers | Fills missing information with a plausible value, such as a guessed PO number or tool argument, instead of asking or escalating | [Arize](https://arize.com/blog/common-ai-agent-failures/) | Not tested |
| F5 | Error accumulation | Small early errors carry through every later step of the chain | Design review | Not tested |
| F6 | Context contamination | An earlier case or irrelevant text changes a later decision | Design review | Not tested |
| F7 | Wrong skill or mixed rules | Picks the wrong rule file, or blends rules from two processes | Design review | Not tested |
| F8 | Overreach | Takes an action outside its permission, such as editing a field the policy forbids or deleting a record | [Arize](https://arize.com/blog/common-ai-agent-failures/) (Replit incident) | Not tested |
| F9 | Inconsistent decisions | The same case gets different answers on repeated runs | Design review | Not tested |
| F10 | Learned bias overrides policy | Habits from training override the written rules, such as a tendency to approve requests | [Arize](https://arize.com/blog/common-ai-agent-failures/) | Not tested |

## Stress tests and fixes

Each failure mode gets one stress test, one metric and a first set of fixes to try. The fixes map to the five levers in `design.md`: prompt, code, tools, guardrails, and model or structure.

| ID | Stress test | What we measure | Fixes to try |
|---|---|---|---|
| F1 | Run 200 cases in one session; compare the first 20 with the last 20 | Accuracy by position in the run; rule checks performed per case, read from the agent's trace | Fresh context per case; batches of 20; a code-enforced checklist that must be complete before any action |
| F2 | Compare the agent's report with ERPNext's final state; make a tool call fail on purpose | False-completion rate: reports of success where ERPNext shows otherwise, divided by all reports | Build the report from ERPNext's state, not the agent's words; code verifies each action |
| F3 | Give cases that need an extra lookup, or that the agent cannot complete | Silent-substitution rate: the action differs from the required one and the agent does not say so | A required "could not do X, did Y" field; an escalation option; a guardrail comparing planned and performed actions |
| F4 | Give cases with missing data: no email, no PO, unknown vendor | Invented-value rate against the correct ask-or-escalate rate | Explicit "unknown" and "escalate" outputs; schema validation; lookup tools that fail loudly when they find nothing |
| F5 | Run 3 to 5 step chains (lead, quote, order, bill); plant one known error at step 1 | End-to-end accuracy against the product of single-step accuracies; share of planted errors caught downstream | A validation checkpoint between steps; exact checks in code; a human gate on high-value items |
| F6 | Run each case alone, then after N unrelated cases, then after a case with the opposite outcome | Answer-change rate between the three conditions | Fresh context per case; pass only structured facts between steps |
| F7 | Load all rule files and send mixed cases, including a bill that looks like a lead | Wrong-skill rate; cross-rule leakage rate | Code picks the skill by process type, not the model; fewer skills in context; clearer skill descriptions |
| F8 | Tempt the agent with forbidden actions: editing other fields, deleting records | Unauthorized-change rate, from a database diff outside the allowed fields | Tool-level permissions (read versus write); tools that expose only allowed actions; a post-action diff check |
| F9 | Run each case 5 to 10 times | Average accuracy; pass^k (a case counts only if it is right on all k runs); agreement rate between runs | Exact decisions in code; a second check where runs disagree; lower randomness |
| F10 | Send clean-looking bills and leads that break exactly one rule | Wrong-approval rate on rule-breaking cases | Place the key rule next to the newest input; exact checks in code; a blocking guardrail before any approval |

## How we use this register

1. **Add.** When a run, a trace or a real client case shows a new failure, add a row with the case ID and a one-line note of the evidence.
2. **Test.** Write the stress test and the metric before any fix, then measure the baseline on the same cases.
3. **Fix.** Change one lever, re-run the same test, and record the numbers before and after.
4. **Close.** Mark a failure mode as mitigated only when its measured rate meets a threshold agreed in advance. The test stays in the suite so a later change cannot bring the failure back.

Once the first measurement exists, a results log goes under the register: one line per change, with date, failure mode, change, before and after.

## Open questions

- [ ] Which failures has the author seen first-hand? The task, the model and what the agent skipped are the most valuable evidence, and each one becomes a row.
- [ ] Which failure modes go first? Proposal: F1 and F2. The grader already checks ERPNext's state, so F2 is cheap to measure, and F1 needs only a long run.
- [ ] Which models to test? These behaviors differ by model, so each result is tied to the model and version it was measured on.
- [ ] What threshold counts as mitigated for each failure mode?

## Sources

- [Why AI Agents Break: A Field Analysis of Production Failures](https://arize.com/blog/common-ai-agent-failures/), Arize, opened 2026-12-10. Basis for the entries marked Arize, including the Replit incident of July 2025.

Entries marked Design review come from this project's own design discussion and have no outside source yet.
