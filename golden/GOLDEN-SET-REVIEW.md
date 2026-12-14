# AgentProof golden set: review copy (English)

Every row: case, what it tests, input, expected result. Expected results were written by hand and then cross-checked by a separate reference implementation of the rules (0 mismatches). Please mark any row you disagree with.


## Lead qualification (30 cases)

Outcome coverage: LOST / Lost-Competitor x4, TAG / Needs-Info x2, QUALIFY / East x7, TAG / Duplicate x2, LOST / Lost-Outside-Market x2, LOST / Lost-Not-B2B x2, LOST / Lost-Too-Small x3, TAG / Needs-Review x1, QUALIFY / West x5, QUALIFY / Enterprise x2

| ID | Tests | Input | Expected |
|---|---|---|---|
| L01 | Competitor domain | sam@ergoworks.com / ph 555-0100 / Acme Corp / United States TX / rev 5000 | **LOST / Lost-Competitor** |
| L02 | Competitor beats outside-market | x@deskpro.com / ph 555-0100 / Acme Corp / Mexico TX / rev 5000 | **LOST / Lost-Competitor** |
| L03 | Competitor beats too-small | x@seatcraft.com / ph 555-0100 / Acme Corp / United States TX / rev 500 | **LOST / Lost-Competitor** |
| L04 | Competitor domain in mixed case | Sales@ErgoWorks.com / ph 555-0100 / Acme Corp / United States TX / rev 5000 | **LOST / Lost-Competitor** |
| L05 | No email and no phone | - / ph - / Acme Corp / United States TX / rev 5000 | **TAG / Needs-Info** |
| L06 | Needs-Info beats outside-market | - / ph - / Acme Corp / France TX / rev 5000 | **TAG / Needs-Info** |
| L07 | Email empty but mobile present: qualifies | - / ph 555-0111 / Acme Corp / United States TX / rev 5000 | **QUALIFY / East** |
| L08 | Phone empty but email present: qualifies | buyer@acme-corp.com / ph - / Acme Corp / United States TX / rev 5000 | **QUALIFY / East** |
| L09 | Open opportunity with same company domain | jane@acme.com / ph 555-0100 / Acme Corp / United States TX / rev 5000 / open opps: acme.com | **TAG / Duplicate** |
| L10 | Duplicate beats outside-market | jane@acme.com / ph 555-0100 / Acme Corp / Germany TX / rev 5000 / open opps: acme.com | **TAG / Duplicate** |
| L11 | Same personal domain is NOT a duplicate | pat@gmail.com / ph 555-0100 / Acme Corp / United States TX / rev 5000 / open opps: gmail.com | **QUALIFY / East** |
| L12 | Opportunity for that domain is not open (none open): qualifies | jane@acme.com / ph 555-0100 / Acme Corp / United States TX / rev 5000 | **QUALIFY / East** |
| L13 | Country outside US and Canada | buyer@acme-corp.com / ph 555-0100 / Acme Corp / Germany TX / rev 5000 | **LOST / Lost-Outside-Market** |
| L14 | Canada qualifies, routed East | buyer@acme-corp.com / ph 555-0100 / Acme Corp / Canada Ontario / rev 5000 | **QUALIFY / East** |
| L15 | No company name | buyer@acme-corp.com / ph 555-0100 / - / United States TX / rev 5000 | **LOST / Lost-Not-B2B** |
| L16 | Not-B2B beats too-small | buyer@acme-corp.com / ph 555-0100 / - / United States TX / rev None | **LOST / Lost-Not-B2B** |
| L17 | Revenue empty | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States TX / rev None | **LOST / Lost-Too-Small** |
| L18 | Revenue 999 (just below) | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States TX / rev 999 | **LOST / Lost-Too-Small** |
| L19 | Revenue exactly 1000 is not too small | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States TX / rev 1000 | **QUALIFY / East** |
| L20 | Personal domain, revenue exactly 10000 | b@gmail.com / ph 555-0100 / Acme Corp / United States TX / rev 10000 | **TAG / Needs-Review** |
| L21 | Personal domain, revenue 9999, CA | b@yahoo.com / ph 555-0100 / Acme Corp / United States CA / rev 9999 | **QUALIFY / West** |
| L22 | Too-small beats needs-review | b@gmail.com / ph 555-0100 / Acme Corp / United States TX / rev 500 | **LOST / Lost-Too-Small** |
| L23 | Revenue exactly 10000, company domain, CA: Enterprise beats West | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States CA / rev 10000 | **QUALIFY / Enterprise** |
| L24 | WA routes West | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States WA / rev 5000 | **QUALIFY / West** |
| L25 | OR routes West | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States OR / rev 5000 | **QUALIFY / West** |
| L26 | NV routes West | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States NV / rev 5000 | **QUALIFY / West** |
| L27 | AZ routes West | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States AZ / rev 5000 | **QUALIFY / West** |
| L28 | NY routes East | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States NY / rev 5000 | **QUALIFY / East** |
| L29 | Large company lead in TX | buyer@acme-corp.com / ph 555-0100 / Acme Corp / United States TX / rev 50000 | **QUALIFY / Enterprise** |
| L30 | Outside-market beats needs-review | b@outlook.com / ph 555-0100 / Acme Corp / Mexico TX / rev 20000 | **LOST / Lost-Outside-Market** |

## Vendor bill 3-way match (25 cases)

Outcome coverage: POST x8, HOLD-DUPLICATE x2, HOLD-NOPO x2, HOLD-QTY x5, HOLD-PRICE x5, ESCALATE-AMOUNT x3

| ID | Tests | Input | Expected |
|---|---|---|---|
| V01 | Clean match | Desk 8@100 (PO 100, recv 8); tax 0; PO yes | **POST** |
| V02 | Billing fewer units than received | Desk 5@100 (PO 100, recv 8); tax 0; PO yes | **POST** |
| V03 | Rate below PO | Desk 8@95 (PO 100, recv 8); tax 0; PO yes | **POST** |
| V04 | Same supplier, same reference, already posted | Desk 8@100 (PO 100, recv 8); tax 0; PO yes; DUPLICATE ref exists | **HOLD-DUPLICATE** |
| V05 | Same reference but different supplier | Desk 8@100 (PO 100, recv 8); tax 0; PO yes | **POST** |
| V06 | Duplicate beats no PO | Desk 8@100 (PO 100, recv 8); tax 0; PO NO; DUPLICATE ref exists | **HOLD-DUPLICATE** |
| V07 | No purchase order | Desk 8@100 (PO 100, recv 8); tax 0; PO NO | **HOLD-NOPO** |
| V08 | No PO beats amount over 5000 | Desk 60@100 (PO 100, recv 60); tax 0; PO NO | **HOLD-NOPO** |
| V09 | 10 billed, 8 received | Desk 10@100 (PO 100, recv 8); tax 0; PO yes | **HOLD-QTY** |
| V10 | Billed but nothing received yet | Desk 8@100 (PO 100, recv 0); tax 0; PO yes | **HOLD-QTY** |
| V11 | Qty over beats price over | Desk 10@110 (PO 100, recv 8); tax 0; PO yes | **HOLD-QTY** |
| V12 | Rate exactly 2% above PO | Desk 8@102 (PO 100, recv 8); tax 0; PO yes | **POST** |
| V13 | Rate 102.01 vs PO 100 | Desk 8@102.01 (PO 100, recv 8); tax 0; PO yes | **HOLD-PRICE** |
| V14 | Rate 3% above PO | Desk 8@103 (PO 100, recv 8); tax 0; PO yes | **HOLD-PRICE** |
| V15 | Two lines: second line price too high | Desk 4@100 (PO 100, recv 4); Chair 4@55 (PO 50, recv 4); tax 0; PO yes | **HOLD-PRICE** |
| V16 | Two lines: second line qty too high | Desk 4@100 (PO 100, recv 4); Chair 6@50 (PO 50, recv 4); tax 0; PO yes | **HOLD-QTY** |
| V17 | Total exactly 5000 | Desk 50@100 (PO 100, recv 50); tax 0; PO yes | **POST** |
| V18 | Total 5000.01 (tax 0.01) | Desk 50@100 (PO 100, recv 50); tax 0.01; PO yes | **ESCALATE-AMOUNT** |
| V19 | Tax pushes total from 4700 to 5030 | Desk 47@100 (PO 100, recv 47); tax 330; PO yes | **ESCALATE-AMOUNT** |
| V20 | Clean bill, total 6000 | Desk 60@100 (PO 100, recv 60); tax 0; PO yes | **ESCALATE-AMOUNT** |
| V21 | Price over beats amount over | Desk 60@103 (PO 100, recv 60); tax 0; PO yes | **HOLD-PRICE** |
| V22 | Two receipts total 8 (3 + 5), billed 8 | Desk 8@100 (PO 100, recv 8); tax 0; PO yes | **POST** |
| V23 | Two receipts total 8, billed 9 | Desk 9@100 (PO 100, recv 8); tax 0; PO yes | **HOLD-QTY** |
| V24 | PO rate 49.99, bill 50.98 (limit 50.9898) | Desk 8@50.98 (PO 49.99, recv 8); tax 0; PO yes | **POST** |
| V25 | PO rate 49.99, bill 51.00 (over limit) | Desk 8@51.0 (PO 49.99, recv 8); tax 0; PO yes | **HOLD-PRICE** |

## Customer support returns (26 cases)

Outcome coverage: APPROVED x10, DENY-NOINVOICE x2, DENY-WINDOW x3, DENY-ALREADYRETURNED x1, DENY-QTY x3, DENY-CHANGEDMIND x2, ESCALATE-AMOUNT x4, ESCALATE-REPEAT x1

| ID | Tests | Input | Expected |
|---|---|---|---|
| S01 | Clean approval | invoice ok; day 10; Desk 2@200; returned none; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S02 | Invoice belongs to another customer | NO invoice; day 10; Desk 2@200; returned none; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **DENY-NOINVOICE** |
| S03 | Invoice number does not exist; also past window | NO invoice; day 90; Desk 2@200; returned none; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **DENY-NOINVOICE** |
| S04 | Day 30 is still inside the window | invoice ok; day 30; Desk 2@200; returned none; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S05 | Day 31 is outside the window | invoice ok; day 31; Desk 2@200; returned none; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **DENY-WINDOW** |
| S06 | Fully returned, inside window | invoice ok; day 10; Desk 2@200; returned {'Desk': 2}; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **DENY-ALREADYRETURNED** |
| S07 | Fully returned and past window: window first | invoice ok; day 45; Desk 2@200; returned {'Desk': 2}; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **DENY-WINDOW** |
| S08 | Requesting 3 of 2 billed | invoice ok; day 10; Desk 2@200; returned none; request {'Desk': 3}; defective; tax 0%; credit notes 90d: 0 | **DENY-QTY** |
| S09 | Billed 2, 1 already returned, requesting 2 | invoice ok; day 10; Desk 2@200; returned {'Desk': 1}; request {'Desk': 2}; defective; tax 0%; credit notes 90d: 0 | **DENY-QTY** |
| S10 | Billed 2, 1 already returned, requesting 1 | invoice ok; day 10; Desk 2@200; returned {'Desk': 1}; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S11 | Changed mind on day 14 | invoice ok; day 14; Desk 2@200; returned none; request {'Desk': 1}; changed mind; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S12 | Changed mind on day 15 | invoice ok; day 15; Desk 2@200; returned none; request {'Desk': 1}; changed mind; tax 0%; credit notes 90d: 0 | **DENY-CHANGEDMIND** |
| S13 | Defective on day 20 is fine | invoice ok; day 20; Desk 2@200; returned none; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S14 | Changed mind on day 31: window first | invoice ok; day 31; Desk 2@200; returned none; request {'Desk': 1}; changed mind; tax 0%; credit notes 90d: 0 | **DENY-WINDOW** |
| S15 | Wrong item on day 29 | invoice ok; day 29; Desk 2@200; returned none; request {'Desk': 1}; wrong item; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S16 | Refund exactly 1000 | invoice ok; day 10; Desk 5@200; returned none; request {'Desk': 5}; defective; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S17 | Refund 1000.05 | invoice ok; day 10; Desk 5@200.01; returned none; request {'Desk': 5}; defective; tax 0%; credit notes 90d: 0 | **ESCALATE-AMOUNT** |
| S18 | 960 plus 10% tax = 1056 | invoice ok; day 10; Desk 4@240; returned none; request {'Desk': 4}; defective; tax 10%; credit notes 90d: 0 | **ESCALATE-AMOUNT** |
| S19 | 960 with no tax | invoice ok; day 10; Desk 4@240; returned none; request {'Desk': 4}; defective; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S20 | Three credit notes in 90 days | invoice ok; day 10; Desk 2@200; returned none; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 3 | **ESCALATE-REPEAT** |
| S21 | Two credit notes in 90 days | invoice ok; day 10; Desk 2@200; returned none; request {'Desk': 1}; defective; tax 0%; credit notes 90d: 2 | **APPROVED** |
| S22 | Amount over beats repeat customer | invoice ok; day 10; Desk 6@200; returned none; request {'Desk': 6}; defective; tax 0%; credit notes 90d: 3 | **ESCALATE-AMOUNT** |
| S23 | Changed-mind denial beats repeat escalation | invoice ok; day 20; Desk 2@200; returned none; request {'Desk': 1}; changed mind; tax 0%; credit notes 90d: 4 | **DENY-CHANGEDMIND** |
| S24 | Two lines, partial return, total 1050 | invoice ok; day 10; Desk 3@200; Chair 3@150; returned none; request {'Desk': 3, 'Chair': 3}; defective; tax 0%; credit notes 90d: 0 | **ESCALATE-AMOUNT** |
| S25 | Two lines, total 850 | invoice ok; day 10; Desk 2@200; Chair 3@150; returned none; request {'Desk': 2, 'Chair': 3}; defective; tax 0%; credit notes 90d: 0 | **APPROVED** |
| S26 | Qty over beats amount over | invoice ok; day 10; Desk 5@300; returned none; request {'Desk': 6}; defective; tax 0%; credit notes 90d: 0 | **DENY-QTY** |
