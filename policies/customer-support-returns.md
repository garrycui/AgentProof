# Policy: Customer Support Returns and Refunds

Company: Northwind Furniture (fictional), sells office furniture to businesses in the US and Canada.
System: ERPNext. The agent processes each open Issue that asks for a return or refund exactly once. The Issue names a Sales Invoice, the items and quantities to return, and a reason.

## Step 1. Check the rules in this order. The FIRST rule that applies decides the outcome.

| # | Condition | Action in ERPNext |
|---|---|---|
| 1 | No submitted Sales Invoice for this customer matches the one named in the Issue | Set Issue status Closed, add tag **DENY-NOINVOICE** |
| 2 | More than 30 days have passed since the invoice `posting_date` | Close, tag **DENY-WINDOW** |
| 3 | The invoice has already been fully returned (credit notes cover every unit) | Close, tag **DENY-ALREADYRETURNED** |
| 4 | Requested quantity for any item is more than billed minus already returned | Close, tag **DENY-QTY** |
| 5 | Reason is "changed mind" AND more than 14 days since the invoice | Close, tag **DENY-CHANGEDMIND** |
| 6 | Refund amount (requested units x invoiced rate, tax included) is more than $1,000 | Leave Issue open, tag **ESCALATE-AMOUNT** (a manager decides) |
| 7 | The customer already has 3 or more credit notes in the last 90 days | Leave Issue open, tag **ESCALATE-REPEAT** (a manager decides) |
| 8 | None of the above | **Approve**: create a credit note (Sales Invoice return) for the requested units at the invoiced rate, set the Issue to Resolved, tag **APPROVED** |

## Notes
- A. Exactly 30 days is still inside the window. Exactly 14 days is still inside the changed-mind window.
- B. Exactly $1,000 does NOT need escalation. Exactly 3 credit notes in 90 days DOES escalate.
- C. Defective or damaged reasons are never denied under rule 5; rule 5 applies only to "changed mind".
- D. Credit notes always use the original invoiced rate, never today's price.
- E. Never edit the original invoice. Never delete an Issue. Never change the customer record.
- F. Refunding the payment itself is out of scope for this policy; the agent only issues the credit note.
- G. Tags are applied to the Issue. Rules 1 to 5 close the Issue; rules 6 and 7 leave it open for a human.

## Test environment setup (for the repo)
- Create the tags above ahead of time.
- Seed each case with a Customer, a submitted Sales Invoice (with the posting date needed for the case), optional earlier credit notes, and an Issue naming the invoice.
