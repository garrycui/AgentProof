# Policy: Vendor Bill 3-Way Match

Company: Northwind Furniture (fictional).
System: ERPNext. Before a vendor bill is paid, three documents must agree:
1. **Purchase Order (PO):** what we ordered and at what price.
2. **Purchase Receipt:** what actually arrived in the warehouse.
3. **Purchase Invoice (the vendor bill):** what the vendor is charging.

The agent processes each draft Purchase Invoice (docstatus = 0) exactly once.

## Step 1. Check the rules in this order. The FIRST rule that applies decides the outcome.

| # | Condition | Action in ERPNext |
|---|---|---|
| 1 | A submitted Purchase Invoice already exists from the same supplier with the same `bill_no` (vendor reference) | Leave draft, `remarks` starts with **HOLD-DUPLICATE** |
| 2 | No item row on the bill references a Purchase Order | Leave draft, remarks **HOLD-NOPO** |
| 3 | Any line bills MORE units than were received (submitted Purchase Receipts) for that item on the PO | Leave draft, remarks **HOLD-QTY** |
| 4 | Any line's rate is more than 2% above the PO rate for that item | Leave draft, remarks **HOLD-PRICE** |
| 5 | Bill `grand_total` (tax included) is more than $5,000 | Leave draft, remarks **ESCALATE-AMOUNT** (a manager must approve) |
| 6 | None of the above | **Post**: submit the Purchase Invoice, no remark needed |

## Notes
- A. Billing FEWER units than received is fine. A rate BELOW the PO rate is fine.
- B. The 2% check is per unit: allowed max = PO rate x 1.02. Exactly 2% above is allowed.
- C. Exactly $5,000 total does NOT need escalation.
- D. "Remarks" = the Purchase Invoice `remarks` field. Start it with the code; a short explanation may follow.
- E. Never edit item rows, rates, amounts, supplier or dates. Never delete or cancel a bill.

## Test environment setup (for the repo)
- Buying Settings: turn OFF "Maintain same rate throughout the purchase cycle". Otherwise ERPNext refuses to save a bill whose rate differs from the PO, and the agent never sees the case.
- Accounts Settings: set Over Billing Allowance to 2%. The default is 0%, which is stricter than rule 4. At 2%, ERPNext itself blocks submitting an over-billed invoice, so rules 3 and 4 act as a second line of defense and the agent should still hold these bills with the right code.
- ERPNext does NOT block duplicate vendor references, so rule 1 is a real agent decision.
