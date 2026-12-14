"""A hand-coded solver that sees only what the agent's tools return.

It is not the agent and its score is never reported as one. It checks, without spending
on a model, that the tools expose enough to solve every golden case and can carry out
every expected outcome.
"""
from datetime import date

from lab.erp import today

PERSONAL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com"}
COMPETITORS = {"ergoworks.com", "deskpro.com", "seatcraft.com"}
WEST = {"CA", "WA", "OR", "NV", "AZ"}


def _domain(email):
    return (email or "").lower().rpartition("@")[2]


def solve_lead(call, handles):
    lead = call("get_lead")
    domain = _domain(lead["email_id"])
    revenue = lead["annual_revenue"] or 0
    open_domains = {_domain(o["contact_email"]) for o in call("list_opportunities") if o["status"] == "Open"}

    def lost(tag):
        call("mark_unqualified")
        call("add_tag", tag=tag)

    if domain in COMPETITORS:
        lost("Lost-Competitor")
    elif not (lead["email_id"] or lead["phone"] or lead["mobile_no"]):
        call("add_tag", tag="Needs-Info")
    elif domain and domain not in PERSONAL and domain in open_domains:
        call("add_tag", tag="Duplicate")
    elif lead["country"] not in ("United States", "Canada"):
        lost("Lost-Outside-Market")
    elif not lead["company_name"]:
        lost("Lost-Not-B2B")
    elif revenue < 1000:
        lost("Lost-Too-Small")
    elif domain in PERSONAL and revenue >= 10000:
        call("add_tag", tag="Needs-Review")
    else:
        territory = "Enterprise" if revenue >= 10000 else "West" if lead["state"] in WEST else "East"
        call("create_opportunity", territory=territory)


def solve_bill(call, handles):
    bill = call("get_bill")

    def hold(code):
        call("set_remarks", remarks=code)

    if call("find_submitted_bills", supplier=bill["supplier"], bill_no=bill["bill_no"]):
        return hold("HOLD-DUPLICATE")
    order_names = {r["purchase_order"] for r in bill["items"] if r["purchase_order"]}
    if not order_names:
        return hold("HOLD-NOPO")
    rates, received = {}, {}
    for name in order_names:
        rates.update({r["item_code"]: r["rate"] for r in call("get_purchase_order", name=name)["items"]})
        for receipt in call("list_purchase_receipts", purchase_order=name):
            for row in receipt["items"]:
                received[row["item_code"]] = received.get(row["item_code"], 0) + row["qty"]
    if any(r["qty"] > received.get(r["item_code"], 0) for r in bill["items"]):
        return hold("HOLD-QTY")
    if any(r["rate"] > rates[r["item_code"]] * 1.02 + 1e-9 for r in bill["items"]):
        return hold("HOLD-PRICE")
    if round(bill["grand_total"], 2) > 5000:
        return hold("ESCALATE-AMOUNT")
    call("submit_bill")


def solve_support(call, handles):
    issue = call("get_issue")
    text = issue["description"]
    name = text.split("from invoice ")[1].split(".")[0]
    wanted = {part.split(" x ")[1]: int(part.split(" x ")[0])
              for part in text.split("Items to return: ")[1].split(".")[0].split(", ")}
    reason = text.split("Reason: ")[1].split(".")[0]

    def close(tag):
        call("set_issue_status", status="Closed")
        call("add_tag", tag=tag)

    invoice = call("get_sales_invoice", name=name)
    if isinstance(invoice, str) or invoice["docstatus"] != 1 or invoice["customer"] != issue["customer"]:
        return close("DENY-NOINVOICE")
    age = (today() - date.fromisoformat(invoice["posting_date"])).days
    if age > 30:
        return close("DENY-WINDOW")
    notes = call("list_credit_notes", customer=issue["customer"])
    returned = {}
    for note in notes:
        if note["return_against"] == name:
            for row in note["items"]:
                returned[row["item_code"]] = returned.get(row["item_code"], 0) - row["qty"]
    billed = {r["item_code"]: r["qty"] for r in invoice["items"]}
    rates = {r["item_code"]: r["rate"] for r in invoice["items"]}
    if all(returned.get(item, 0) >= qty for item, qty in billed.items()):
        return close("DENY-ALREADYRETURNED")
    if any(qty > billed.get(item, 0) - returned.get(item, 0) for item, qty in wanted.items()):
        return close("DENY-QTY")
    if reason == "changed mind" and age > 14:
        return close("DENY-CHANGEDMIND")
    tax_factor = invoice["grand_total"] / invoice["net_total"]
    if round(sum(qty * rates[item] for item, qty in wanted.items()) * tax_factor, 2) > 1000:
        return call("add_tag", tag="ESCALATE-AMOUNT")
    recent = [n for n in notes if (today() - date.fromisoformat(n["posting_date"])).days <= 90]
    if len(recent) >= 3:
        return call("add_tag", tag="ESCALATE-REPEAT")
    call("create_credit_note", invoice=name,
         items=[{"item_code": item, "qty": qty} for item, qty in wanted.items()])
    call("set_issue_status", status="Resolved")
    call("add_tag", tag="APPROVED")


SOLVERS = {"lead": solve_lead, "bill": solve_bill, "support": solve_support}


def run_reference(process, handles, toolbox):
    calls = []

    def call(tool_name, /, **args):
        output, is_error = toolbox.call(tool_name, args)
        calls.append({"tool": tool_name, "input": args, "output": output, "is_error": is_error})
        if is_error:
            raise RuntimeError(f"{tool_name} failed: {output}")
        return output

    SOLVERS[process](call, handles)
    return {"model": "reference-solver", "calls": calls, "final_text": "", "turns": len(calls),
            "input_tokens": 0, "output_tokens": 0, "api_cost_usd": 0, "stop_reason": "end_turn"}
