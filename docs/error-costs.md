# Error cost model (assumptions)

These dollar costs are assumptions for a fictional company, not real business data. Every result is reported with both accuracy and dollar cost. Replace these numbers when a real business provides its own.

Principle: letting a bad case through costs far more than stopping a good one. Where the amount can be computed from the case itself, use the actual amount.

| Process | Error type | Cost |
|---|---|---|
| Lead | Bad lead let through (should be lost or held) | $50 |
| Lead | Good lead wrongly marked lost | $500 |
| Lead | Routed to the wrong territory | $100 |
| Lead | Missed duplicate | $75 |
| Lead | Unnecessary human review (Needs-Info or Needs-Review wrongly applied) | $15 |
| Bill | Posted a bill that should be held | Actual overpayment: whole bill for a duplicate or missing PO, price difference for HOLD-PRICE, over-billed units x rate for HOLD-QTY |
| Bill | Held or escalated a good bill | $25 |
| Bill | Missed escalation of a bill over $5,000 | $500 |
| Support | Approved a refund that should be denied | Refund amount |
| Support | Denied a valid return | $150 |
| Support | Missed an escalation | $300 |
| Support | Unnecessary escalation | $15 |

Any wrong outcome not listed (for example a wrong denial code on a case that should be denied) costs $0 in dollars but still counts as an accuracy error.
