"""Seed every golden case and read the records back from ERPNext.

Usage: python -m seed.verify [case ids...]
"""
import sys

from lab.erp import ERP, ERPError, days_ago
from seed.reset import reset
from seed.seed import ensure_masters, load_cases, seed_case


def _check(problems, label, actual, wanted):
    if actual != wanted:
        problems.append(f"{label}: ERPNext has {actual!r}, case says {wanted!r}")


def check_lead(erp, case, handles):
    problems = []
    lead = erp.get("Lead", handles["lead"])
    data = case["lead"]
    for field in ("company_name", "phone", "mobile_no", "country", "state"):
        _check(problems, field, lead.get(field) or "", data[field])
    _check(problems, "email_id", (lead.get("email_id") or "").lower(), data["email_id"].lower())
    _check(problems, "annual_revenue", lead.get("annual_revenue") or 0, data["annual_revenue"] or 0)
    _check(problems, "status", lead["status"], "Lead")
    _check(problems, "qualification_status", lead["qualification_status"], "In Process")
    opps = erp.list("Opportunity", fields=["status", "contact_email"])
    for status, key in (("Open", "open_opportunity_domains"), ("Closed", "closed_opportunity_domains")):
        _check(problems, key, sorted(o["contact_email"].split("@")[1] for o in opps if o["status"] == status),
               sorted(case[key]))
    return problems


def check_bill(erp, case, handles):
    problems = []
    bill = erp.get("Purchase Invoice", handles["purchase_invoice"])
    _check(problems, "docstatus", bill["docstatus"], 0)
    _check(problems, "supplier/bill_no", (bill["supplier"], bill["bill_no"]),
           (case["supplier"], case["bill_no"]))
    _check(problems, "lines", [(r["item_code"], r["qty"], r["rate"]) for r in bill["items"]],
           [(l["item"], l["qty"], l["rate"]) for l in case["bill_lines"]])
    total = round(sum(l["qty"] * l["rate"] for l in case["bill_lines"]) + case["tax"], 2)
    _check(problems, "grand_total", round(bill["grand_total"], 2), total)
    _check(problems, "linked to PO", all(r.get("purchase_order") for r in bill["items"]),
           case["linked_to_po"])
    if case["linked_to_po"]:
        po = erp.get("Purchase Order", handles["purchase_order"])
        _check(problems, "PO rates", {r["item_code"]: r["rate"] for r in po["items"]},
               case["po_rates"])
        _check(problems, "received", {r["item_code"]: r["received_qty"] for r in po["items"]},
               case["received"])
        if case.get("receipts"):
            _check(problems, "receipt count", len(erp.list("Purchase Receipt")), len(case["receipts"]))
    earlier = erp.list("Purchase Invoice", [["docstatus", "=", 1]], ["supplier", "bill_no"])
    _check(problems, "earlier bills", earlier, case["existing_submitted_bills"])
    return problems


def check_support(erp, case, handles):
    problems = []
    issue = erp.get("Issue", handles["issue"])
    _check(problems, "issue status", issue["status"], "Open")
    found = bool(erp.list("Sales Invoice", [["name", "=", handles["invoice"]], ["docstatus", "=", 1],
                                            ["customer", "=", handles["customer"]]]))
    _check(problems, "invoice found for customer", found, case["invoice_found_for_customer"])
    notes = erp.list("Sales Invoice", [["is_return", "=", 1], ["customer", "=", handles["customer"]],
                                       ["docstatus", "=", 1], ["posting_date", ">=", days_ago(90)]],
                     ["name", "return_against"])
    others = [n for n in notes if n["return_against"] != handles["invoice"]]
    _check(problems, "earlier credit notes", len(others), case["credit_notes_last_90_days"])
    if found:
        invoice = erp.get("Sales Invoice", handles["invoice"])
        _check(problems, "posting_date", invoice["posting_date"], days_ago(case["days_since_invoice"]))
        _check(problems, "lines", [(r["item_code"], r["qty"], r["rate"]) for r in invoice["items"]],
               [(l["item"], l["qty"], l["rate"]) for l in case["invoice_lines"]])
        net = sum(l["qty"] * l["rate"] for l in case["invoice_lines"])
        _check(problems, "grand_total", round(invoice["grand_total"], 2),
               round(net * (1 + case["tax_pct"] / 100), 2))
        returned = {}
        for note in notes:
            if note["return_against"] == handles["invoice"]:
                for row in erp.get("Sales Invoice", note["name"])["items"]:
                    returned[row["item_code"]] = returned.get(row["item_code"], 0) - row["qty"]
        _check(problems, "already returned", returned, case["already_returned"])
    return problems


CHECKS = {"lead": check_lead, "bill": check_bill, "support": check_support}


def main(wanted):
    erp = ERP()
    ensure_masters(erp)
    cases = [(p, c) for p, c in load_cases() if not wanted or c["id"] in wanted]
    failed = 0
    for process, case in cases:
        reset()
        try:
            problems = CHECKS[process](erp, case, seed_case(erp, process, case))
        except ERPError as error:
            problems = [str(error)]
        failed += bool(problems)
        print(f"{case['id']} {'ok' if not problems else 'FAIL ' + ' | '.join(problems)}", flush=True)
    reset()
    print(f"{len(cases) - failed}/{len(cases)} cases seeded and read back correctly")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
