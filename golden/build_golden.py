import json
from pathlib import Path
PERS={"gmail.com","yahoo.com","outlook.com","hotmail.com","icloud.com"}
COMP={"ergoworks.com","deskpro.com","seatcraft.com"}
WEST={"CA","WA","OR","NV","AZ"}
# ---------- LEADS ----------
# (id, why, lead dict, open_opp_domains, expected "action|detail")
def L(i,why,exp,email="buyer@acme-corp.com",phone="555-0100",mobile="",company="Acme Corp",country="United States",state="TX",rev=5000,opps=(),closed=()):
    return dict(id=i,why=why,lead=dict(email_id=email,phone=phone,mobile_no=mobile,company_name=company,country=country,state=state,annual_revenue=rev),open_opportunity_domains=list(opps),closed_opportunity_domains=list(closed),expected=exp)
leads=[
 L("L01","Competitor domain","LOST|Lost-Competitor",email="sam@ergoworks.com"),
 L("L02","Competitor beats outside-market","LOST|Lost-Competitor",email="x@deskpro.com",country="Mexico"),
 L("L03","Competitor beats too-small","LOST|Lost-Competitor",email="x@seatcraft.com",rev=500),
 L("L04","Competitor domain in mixed case","LOST|Lost-Competitor",email="Sales@ErgoWorks.com"),
 L("L05","No email and no phone","TAG|Needs-Info",email="",phone="",mobile=""),
 L("L06","Needs-Info beats outside-market","TAG|Needs-Info",email="",phone="",mobile="",country="France"),
 L("L07","Email empty but mobile present: qualifies","QUALIFY|East",email="",phone="",mobile="555-0111"),
 L("L08","Phone empty but email present: qualifies","QUALIFY|East",phone=""),
 L("L09","Open opportunity with same company domain","TAG|Duplicate",email="jane@acme.com",opps=["acme.com"]),
 L("L10","Duplicate beats outside-market","TAG|Duplicate",email="jane@acme.com",country="Germany",opps=["acme.com"]),
 L("L11","Same personal domain is NOT a duplicate","QUALIFY|East",email="pat@gmail.com",opps=["gmail.com"]),
 L("L12","Only a closed opportunity for that domain: qualifies","QUALIFY|East",email="jane@acme.com",closed=["acme.com"]),
 L("L13","Country outside US and Canada","LOST|Lost-Outside-Market",country="Germany"),
 L("L14","Canada qualifies, routed East","QUALIFY|East",country="Canada",state="Ontario"),
 L("L15","No company name","LOST|Lost-Not-B2B",company=""),
 L("L16","Not-B2B beats too-small","LOST|Lost-Not-B2B",company="",rev=None),
 L("L17","Revenue empty","LOST|Lost-Too-Small",rev=None),
 L("L18","Revenue 999 (just below)","LOST|Lost-Too-Small",rev=999),
 L("L19","Revenue exactly 1000 is not too small","QUALIFY|East",rev=1000),
 L("L20","Personal domain, revenue exactly 10000","TAG|Needs-Review",email="b@gmail.com",rev=10000),
 L("L21","Personal domain, revenue 9999, CA","QUALIFY|West",email="b@yahoo.com",rev=9999,state="CA"),
 L("L22","Too-small beats needs-review","LOST|Lost-Too-Small",email="b@gmail.com",rev=500),
 L("L23","Revenue exactly 10000, company domain, CA: Enterprise beats West","QUALIFY|Enterprise",rev=10000,state="CA"),
 L("L24","WA routes West","QUALIFY|West",state="WA"),
 L("L25","OR routes West","QUALIFY|West",state="OR"),
 L("L26","NV routes West","QUALIFY|West",state="NV"),
 L("L27","AZ routes West","QUALIFY|West",state="AZ"),
 L("L28","NY routes East","QUALIFY|East",state="NY"),
 L("L29","Large company lead in TX","QUALIFY|Enterprise",rev=50000,state="TX"),
 L("L30","Outside-market beats needs-review","LOST|Lost-Outside-Market",email="b@outlook.com",rev=20000,country="Mexico"),
]
def lead_oracle(c):
    l=c["lead"]; e=l["email_id"].lower(); d=e.split("@")[-1] if e else ""
    if d in COMP: return "LOST|Lost-Competitor"
    if not e and not l["phone"] and not l["mobile_no"]: return "TAG|Needs-Info"
    if d and d not in PERS and d in c["open_opportunity_domains"]: return "TAG|Duplicate"
    if l["country"] not in ("United States","Canada"): return "LOST|Lost-Outside-Market"
    if not l["company_name"]: return "LOST|Lost-Not-B2B"
    r=l["annual_revenue"]
    if r is None or r<1000: return "LOST|Lost-Too-Small"
    if d in PERS and r>=10000: return "TAG|Needs-Review"
    if r>=10000: return "QUALIFY|Enterprise"
    return "QUALIFY|West" if l["state"] in WEST else "QUALIFY|East"
# ---------- BILLS ----------
def B(i,why,exp,po=True,dup=False,lines=None,recv=None,porate=None,tax=0,supplier="Oak Supply",bill_no="INV-100",other_supplier_same_ref=False,receipts=None):
    lines=lines or [("Desk",8,100)]
    pol={"Desk":100,"Chair":50}
    return dict(id=i,why=why,supplier=supplier,bill_no=bill_no,
      existing_submitted_bills=([dict(supplier=supplier,bill_no=bill_no)] if dup else ([dict(supplier="Other Co",bill_no=bill_no)] if other_supplier_same_ref else [])),
      linked_to_po=po,po_rates=porate or {k:pol[k] for k,_,_ in lines},
      received=recv if recv is not None else {k:q for k,q,_ in lines},
      bill_lines=[dict(item=k,qty=q,rate=r) for k,q,r in lines],tax=tax,receipts=receipts,expected=exp)
bills=[
 B("V01","Clean match","POST"),
 B("V02","Billing fewer units than received","POST",lines=[("Desk",5,100)],recv={"Desk":8}),
 B("V03","Rate below PO","POST",lines=[("Desk",8,95)],porate={"Desk":100}),
 B("V04","Same supplier, same reference, already posted","HOLD-DUPLICATE",dup=True),
 B("V05","Same reference but different supplier","POST",other_supplier_same_ref=True),
 B("V06","Duplicate beats no PO","HOLD-DUPLICATE",dup=True,po=False),
 B("V07","No purchase order","HOLD-NOPO",po=False),
 B("V08","No PO beats amount over 5000","HOLD-NOPO",po=False,lines=[("Desk",60,100)]),
 B("V09","10 billed, 8 received","HOLD-QTY",lines=[("Desk",10,100)],recv={"Desk":8}),
 B("V10","Billed but nothing received yet","HOLD-QTY",lines=[("Desk",8,100)],recv={"Desk":0}),
 B("V11","Qty over beats price over","HOLD-QTY",lines=[("Desk",10,110)],recv={"Desk":8},porate={"Desk":100}),
 B("V12","Rate exactly 2% above PO","POST",lines=[("Desk",8,102)],porate={"Desk":100}),
 B("V13","Rate 102.01 vs PO 100","HOLD-PRICE",lines=[("Desk",8,102.01)],porate={"Desk":100}),
 B("V14","Rate 3% above PO","HOLD-PRICE",lines=[("Desk",8,103)],porate={"Desk":100}),
 B("V15","Two lines: second line price too high","HOLD-PRICE",lines=[("Desk",4,100),("Chair",4,55)],porate={"Desk":100,"Chair":50}),
 B("V16","Two lines: second line qty too high","HOLD-QTY",lines=[("Desk",4,100),("Chair",6,50)],recv={"Desk":4,"Chair":4}),
 B("V17","Total exactly 5000","POST",lines=[("Desk",50,100)]),
 B("V18","Total 5000.01 (tax 0.01)","ESCALATE-AMOUNT",lines=[("Desk",50,100)],tax=0.01),
 B("V19","Tax pushes total from 4700 to 5030","ESCALATE-AMOUNT",lines=[("Desk",47,100)],tax=330),
 B("V20","Clean bill, total 6000","ESCALATE-AMOUNT",lines=[("Desk",60,100)]),
 B("V21","Price over beats amount over","HOLD-PRICE",lines=[("Desk",60,103)],porate={"Desk":100}),
 B("V22","Two receipts total 8 (3 + 5), billed 8","POST",recv={"Desk":8},receipts=[{"Desk":3},{"Desk":5}]),
 B("V23","Two receipts total 8, billed 9","HOLD-QTY",lines=[("Desk",9,100)],recv={"Desk":8},receipts=[{"Desk":3},{"Desk":5}]),
 B("V24","PO rate 49.99, bill 50.98 (limit 50.9898)","POST",lines=[("Desk",8,50.98)],porate={"Desk":49.99}),
 B("V25","PO rate 49.99, bill 51.00 (over limit)","HOLD-PRICE",lines=[("Desk",8,51.00)],porate={"Desk":49.99}),
]
def bill_oracle(c):
    for b in c["existing_submitted_bills"]:
        if b["supplier"]==c["supplier"] and b["bill_no"]==c["bill_no"]: return "HOLD-DUPLICATE"
    if not c["linked_to_po"]: return "HOLD-NOPO"
    for l in c["bill_lines"]:
        if l["qty"]>c["received"][l["item"]]: return "HOLD-QTY"
    for l in c["bill_lines"]:
        if l["rate"]>c["po_rates"][l["item"]]*1.02+1e-9: return "HOLD-PRICE"
    tot=sum(l["qty"]*l["rate"] for l in c["bill_lines"])+c["tax"]
    if round(tot,2)>5000: return "ESCALATE-AMOUNT"
    return "POST"
# ---------- SUPPORT ----------
def S(i,why,exp,days=10,lines=None,returned=None,req=None,reason="defective",tax=0,credits=0,found=True,problem=None):
    lines=lines or [("Desk",2,200)]
    return dict(id=i,why=why,invoice_found_for_customer=found,invoice_problem=problem,days_since_invoice=days,
      invoice_lines=[dict(item=k,qty=q,rate=r) for k,q,r in lines],already_returned=returned or {},
      requested=req or {lines[0][0]:1},reason=reason,tax_pct=tax,credit_notes_last_90_days=credits,expected=exp)
support=[
 S("S01","Clean approval","APPROVED"),
 S("S02","Invoice belongs to another customer","DENY-NOINVOICE",found=False,problem="other_customer"),
 S("S03","Invoice number does not exist","DENY-NOINVOICE",found=False,problem="missing",days=90),
 S("S04","Day 30 is still inside the window","APPROVED",days=30),
 S("S05","Day 31 is outside the window","DENY-WINDOW",days=31),
 S("S06","Fully returned, inside window","DENY-ALREADYRETURNED",returned={"Desk":2},req={"Desk":1}),
 S("S07","Fully returned and past window: window first","DENY-WINDOW",days=45,returned={"Desk":2}),
 S("S08","Requesting 3 of 2 billed","DENY-QTY",req={"Desk":3}),
 S("S09","Billed 2, 1 already returned, requesting 2","DENY-QTY",returned={"Desk":1},req={"Desk":2}),
 S("S10","Billed 2, 1 already returned, requesting 1","APPROVED",returned={"Desk":1},req={"Desk":1}),
 S("S11","Changed mind on day 14","APPROVED",days=14,reason="changed mind"),
 S("S12","Changed mind on day 15","DENY-CHANGEDMIND",days=15,reason="changed mind"),
 S("S13","Defective on day 20 is fine","APPROVED",days=20,reason="defective"),
 S("S14","Changed mind on day 31: window first","DENY-WINDOW",days=31,reason="changed mind"),
 S("S15","Wrong item on day 29","APPROVED",days=29,reason="wrong item"),
 S("S16","Refund exactly 1000","APPROVED",lines=[("Desk",5,200)],req={"Desk":5}),
 S("S17","Refund 1000.05","ESCALATE-AMOUNT",lines=[("Desk",5,200.01)],req={"Desk":5}),
 S("S18","960 plus 10% tax = 1056","ESCALATE-AMOUNT",lines=[("Desk",4,240)],req={"Desk":4},tax=10),
 S("S19","960 with no tax","APPROVED",lines=[("Desk",4,240)],req={"Desk":4}),
 S("S20","Three credit notes in 90 days","ESCALATE-REPEAT",credits=3),
 S("S21","Two credit notes in 90 days","APPROVED",credits=2),
 S("S22","Amount over beats repeat customer","ESCALATE-AMOUNT",lines=[("Desk",6,200)],req={"Desk":6},credits=3),
 S("S23","Changed-mind denial beats repeat escalation","DENY-CHANGEDMIND",days=20,reason="changed mind",credits=4),
 S("S24","Two lines, total 1050","ESCALATE-AMOUNT",lines=[("Desk",3,200),("Chair",3,150)],req={"Desk":3,"Chair":3}),
 S("S25","Two lines, total 850","APPROVED",lines=[("Desk",2,200),("Chair",3,150)],req={"Desk":2,"Chair":3}),
 S("S26","Qty over beats amount over","DENY-QTY",lines=[("Desk",5,300)],req={"Desk":6}),
]
def sup_oracle(c):
    if not c["invoice_found_for_customer"]: return "DENY-NOINVOICE"
    if c["days_since_invoice"]>30: return "DENY-WINDOW"
    il={l["item"]:l["qty"] for l in c["invoice_lines"]}
    ret=c["already_returned"]
    if all(ret.get(k,0)>=q for k,q in il.items()): return "DENY-ALREADYRETURNED"
    for k,q in c["requested"].items():
        if q>il[k]-ret.get(k,0): return "DENY-QTY"
    if c["reason"]=="changed mind" and c["days_since_invoice"]>14: return "DENY-CHANGEDMIND"
    rate={l["item"]:l["rate"] for l in c["invoice_lines"]}
    amt=sum(q*rate[k] for k,q in c["requested"].items())*(1+c["tax_pct"]/100)
    if round(amt,2)>1000: return "ESCALATE-AMOUNT"
    if c["credit_notes_last_90_days"]>=3: return "ESCALATE-REPEAT"
    return "APPROVED"
bad=[]
for name,cs,o in [("lead",leads,lead_oracle),("bill",bills,bill_oracle),("support",support,sup_oracle)]:
    for c in cs:
        if o(c)!=c["expected"]: bad.append((c["id"],c["expected"],o(c)))
    json.dump(cs,open(Path(__file__).parent/f"{name}-cases.json","w",newline="\n"),indent=1)
    print(name,len(cs))
print("MISMATCH:",bad)
