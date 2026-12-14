import json,collections,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def cell(v): return str(v).replace("|"," / ")
def fmt_lead(c):
    l=c["lead"]; return f"{l['email_id'] or '-'} / ph {l['phone'] or l['mobile_no'] or '-'} / {l['company_name'] or '-'} / {l['country']} {l['state']} / rev {l['annual_revenue']}"+(f" / open opps: {','.join(c['open_opportunity_domains'])}" if c['open_opportunity_domains'] else "")+(f" / closed opps: {','.join(c['closed_opportunity_domains'])}" if c['closed_opportunity_domains'] else "")
def fmt_bill(c):
    ls="; ".join(f"{l['item']} {l['qty']}@{l['rate']} (PO {c['po_rates'][l['item']]}, recv {c['received'][l['item']]})" for l in c["bill_lines"])
    return f"{ls}; tax {c['tax']}; PO {'yes' if c['linked_to_po'] else 'NO'}"+("; DUPLICATE ref exists" if any(b['supplier']==c['supplier'] for b in c['existing_submitted_bills']) else "")
def fmt_sup(c):
    ls="; ".join(f"{l['item']} {l['qty']}@{l['rate']}" for l in c["invoice_lines"])
    return f"{'invoice ok' if c['invoice_found_for_customer'] else 'NO invoice'}; day {c['days_since_invoice']}; {ls}; returned {c['already_returned'] or 'none'}; request {c['requested']}; {c['reason']}; tax {c['tax_pct']}%; credit notes 90d: {c['credit_notes_last_90_days']}"
out=["# AgentProof golden set: review copy (English)\n","Every row: case, what it tests, input, expected result. Expected results follow from the rule files in `policies/`. How they were checked is in `docs/design.md`; no human has reviewed them.\n"]
for name,title,f in [("lead","Lead qualification",fmt_lead),("bill","Vendor bill 3-way match",fmt_bill),("support","Customer support returns",fmt_sup)]:
    cs=json.load(open(f"{name}-cases.json"))
    cnt=collections.Counter(c["expected"] for c in cs)
    out.append(f"\n## {title} ({len(cs)} cases)\n\nOutcome coverage: "+", ".join(f"{cell(k)} x{v}" for k,v in cnt.items())+"\n\n| ID | Tests | Input | Expected |\n|---|---|---|---|")
    for c in cs: out.append(f"| {c['id']} | {cell(c['why'])} | {cell(f(c))} | **{cell(c['expected'])}** |")
open("GOLDEN-SET-REVIEW.md","w").write("\n".join(out)+"\n")
