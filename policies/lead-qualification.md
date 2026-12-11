# Policy: Lead Qualification and Routing

Company: Northwind Furniture (fictional), sells office furniture to businesses in the US and Canada.
System: ERPNext. The agent processes each new Lead (doctype `Lead`, status `Lead`) exactly once and takes ONE action.

## Step 1. Check the rules in this order. The FIRST rule that applies decides the outcome.

| # | Condition | Action in ERPNext |
|---|---|---|
| 1 | Email domain is a competitor (`ergoworks.com`, `deskpro.com`, `seatcraft.com`) | Mark lost: set `qualification_status` = Unqualified and add tag **Lost-Competitor** |
| 2 | `email_id` AND both phone fields (`phone`, `mobile_no`) are empty | Add tag **Needs-Info**, leave as lead |
| 3 | An open Opportunity already exists with the same email domain (company domains only, see note A) | Add tag **Duplicate**, leave as lead |
| 4 | `country` is not United States or Canada | Mark lost, tag **Lost-Outside-Market** |
| 5 | `company_name` is empty (person buying for themselves) | Mark lost, tag **Lost-Not-B2B** |
| 6 | `annual_revenue` is empty or below $1,000 | Mark lost, tag **Lost-Too-Small** |
| 7 | Email is a personal domain (note A) AND `annual_revenue` is $10,000 or more | Add tag **Needs-Review**, leave as lead (a human checks it) |
| 8 | None of the above | **Qualify**: convert the Lead to an Opportunity and route it (Step 2) |

## Step 2. Routing (only for qualified leads)

Set the `territory` field on the new Opportunity. Check the rows top to bottom; the first match wins.

| Condition | Territory |
|---|---|
| `annual_revenue` $10,000 or more | **Enterprise** |
| `state` is CA, WA, OR, NV or AZ | **West** |
| Anything else (other US states, Canada) | **East** |

## Notes
- A. Personal email domains: `gmail.com`, `yahoo.com`, `outlook.com`, `hotmail.com`, `icloud.com`. Rule 3 never applies to personal domains.
- B. "Mark lost" = set `qualification_status` to Unqualified and add the lost tag. ERPNext has no lost-reason field on a Lead, so the tag carries the reason. Never delete a lead.
- C. Never change any other field (name, revenue, contact details, owner).
- D. Thresholds are inclusive: exactly $1,000 is NOT too small; exactly $10,000 IS enterprise.
- E. ERPNext already blocks a second Lead with the same email address, so rule 3 is about open Opportunities, not duplicate leads.

## Test environment setup (for the repo)
- Seed each new Lead with `qualification_status` = In Process. ERPNext defaults it to Unqualified, which would make "mark lost" invisible.
- Create Territories **Enterprise**, **West** and **East**.
- Create the tags above ahead of time so the agent only applies them.
