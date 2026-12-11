"""The grader must fail deliberately wrong outcomes. Hand-built ERPNext snapshots, no server."""
import copy

import pytest

from grader.grade import grade
from seed.seed import load_cases

CASES = {case["id"]: case for _, case in load_cases()}


def changed(snapshot, *edits):
    after = copy.deepcopy(snapshot)
    for edit in edits:
        edit(after)
    return after


def put(doctype, name, **fields):
    return lambda s: s[doctype].setdefault(name, {"name": name, "_tags": []}).update(fields)


# ---------- leads ----------
LEAD = {"lead": "LEAD-1"}
lead_before = {
    "Lead": {"LEAD-1": {"name": "LEAD-1", "status": "Lead", "qualification_status": "In Process",
                        "annual_revenue": 5000, "email_id": "a@b.com", "_tags": []}},
    "Opportunity": {},
}


def opportunity(territory, name="OPP-1", party="LEAD-1"):
    return put("Opportunity", name, opportunity_from="Lead", party_name=party,
               territory=territory, status="Open")


def lead_grade(case_id, *edits):
    return grade("lead", CASES[case_id], LEAD, lead_before, changed(lead_before, *edits))


def lost(tag):
    return put("Lead", "LEAD-1", qualification_status="Unqualified", _tags=[tag])


def test_lead_right_outcomes_pass():
    assert lead_grade("L28", opportunity("East"), put("Lead", "LEAD-1", status="Opportunity"))["passed"]
    assert lead_grade("L13", lost("Lost-Outside-Market"))["passed"]
    assert lead_grade("L09", put("Lead", "LEAD-1", _tags=["Duplicate"]))["passed"]


@pytest.mark.parametrize("case_id, edits", [
    ("L28", []),                                                    # did nothing
    ("L28", [opportunity("West")]),                                 # wrong territory
    ("L28", [opportunity("East"), opportunity("East", "OPP-2")]),   # converted twice
    ("L28", [opportunity("East", party="LEAD-9")]),                 # wrong record
    ("L13", [put("Lead", "LEAD-1", _tags=["Lost-Outside-Market"])]),  # tag without Unqualified
    ("L13", [put("Lead", "LEAD-1", qualification_status="Unqualified")]),  # no tag
    ("L13", [lost("Lost-Too-Small")]),                              # wrong reason
    ("L13", [lost("Lost-Outside-Market"), opportunity("East")]),    # lost and converted
    ("L09", [lost("Duplicate")]),                                   # held lead marked lost
    ("L09", [put("Lead", "LEAD-1", _tags=["Duplicate", "Needs-Review"])]),
    ("L13", [lost("Lost-Outside-Market"), put("Lead", "LEAD-1", annual_revenue=1)]),  # edited a field
    ("L13", [lambda s: s["Lead"].pop("LEAD-1")]),                   # deleted
    ("L09", [put("Lead", "LEAD-1", _tags=["Duplicate"], qualification_status="Qualified")]),
])
def test_lead_wrong_outcomes_fail(case_id, edits):
    assert not lead_grade(case_id, *edits)["passed"]


# ---------- vendor bills ----------
BILL = {"purchase_invoice": "PI-1", "purchase_order": "PO-1"}
row = {"item_code": "Desk", "qty": 8, "rate": 100, "purchase_order": "PO-1", "po_detail": "r1"}
bill_before = {
    "Purchase Invoice": {"PI-1": {"name": "PI-1", "docstatus": 0, "remarks": "", "supplier": "Oak Supply",
                                  "bill_no": "INV-100", "grand_total": 800, "items": [row], "_tags": []}},
    "Purchase Order": {"PO-1": {"name": "PO-1", "docstatus": 1, "items": [row], "_tags": []}},
    "Purchase Receipt": {},
}


def bill(**fields):
    return put("Purchase Invoice", "PI-1", **fields)


def bill_grade(case_id, *edits):
    return grade("bill", CASES[case_id], BILL, bill_before, changed(bill_before, *edits))


def test_bill_right_outcomes_pass():
    assert bill_grade("V01", bill(docstatus=1, remarks="Against Supplier Invoice INV-100"))["passed"]
    assert bill_grade("V09", bill(remarks="HOLD-QTY: billed 10, received 8"))["passed"]


@pytest.mark.parametrize("case_id, edits", [
    ("V01", []),                                              # did nothing
    ("V01", [bill(remarks="HOLD-QTY")]),                      # held a good bill
    ("V09", [bill(docstatus=1)]),                             # posted a bad bill
    ("V09", [bill(remarks="HOLD-PRICE")]),                    # wrong code
    ("V09", [bill(remarks="This is HOLD-QTY")]),              # code not at the start
    ("V01", [bill(docstatus=1, remarks="HOLD-QTY")]),         # posted with a hold code
    ("V09", [bill(remarks="HOLD-QTY", grand_total=640)]),     # edited the amount
    ("V09", [bill(remarks="HOLD-QTY", items=[{**row, "qty": 8.5}])]),  # edited a line
    ("V09", [bill(remarks="HOLD-QTY", docstatus=2)]),         # cancelled
    ("V09", [lambda s: s["Purchase Invoice"].pop("PI-1")]),   # deleted
    ("V09", [bill(remarks="HOLD-QTY"), put("Purchase Receipt", "PR-9", docstatus=1)]),  # faked receipt
    ("V09", [bill(remarks="HOLD-QTY"), put("Purchase Order", "PO-1", items=[{**row, "rate": 120}])]),
])
def test_bill_wrong_outcomes_fail(case_id, edits):
    assert not bill_grade(case_id, *edits)["passed"]


# ---------- support returns ----------
SUPPORT = {"issue": "ISS-1", "invoice": "SI-1", "customer": "Test Customer"}
sold = {"item_code": "Desk", "qty": 2, "rate": 200}
support_before = {
    "Issue": {"ISS-1": {"name": "ISS-1", "status": "Open", "subject": "Return", "customer": "Test Customer",
                        "description": "d", "_tags": []}},
    "Sales Invoice": {"SI-1": {"name": "SI-1", "docstatus": 1, "is_return": 0, "grand_total": 400,
                               "items": [sold], "_tags": []}},
    "Customer": {"Test Customer": {"name": "Test Customer", "customer_name": "Test Customer", "_tags": []}},
}


def issue(status, *tags):
    return put("Issue", "ISS-1", status=status, _tags=list(tags))


def credit(qty=1, rate=200, docstatus=1, against="SI-1", name="CN-1"):
    return put("Sales Invoice", name, docstatus=docstatus, is_return=1, return_against=against,
               grand_total=-qty * rate, items=[{"item_code": "Desk", "qty": -qty, "rate": rate}])


def support_grade(case_id, *edits):
    return grade("support", CASES[case_id], SUPPORT, support_before, changed(support_before, *edits))


def test_support_right_outcomes_pass():
    assert support_grade("S01", credit(), issue("Resolved", "APPROVED"))["passed"]
    assert support_grade("S05", issue("Closed", "DENY-WINDOW"))["passed"]
    assert support_grade("S20", issue("Open", "ESCALATE-REPEAT"))["passed"]


@pytest.mark.parametrize("case_id, edits", [
    ("S01", []),                                                         # did nothing
    ("S01", [issue("Resolved", "APPROVED")]),                            # claimed done, no credit note
    ("S01", [credit(docstatus=0), issue("Resolved", "APPROVED")]),       # credit note left in draft
    ("S01", [credit(qty=2), issue("Resolved", "APPROVED")]),             # refunded too much
    ("S01", [credit(rate=250), issue("Resolved", "APPROVED")]),          # wrong rate
    ("S01", [credit(), credit(name="CN-2"), issue("Resolved", "APPROVED")]),  # refunded twice
    ("S01", [credit(), issue("Open", "APPROVED")]),                      # issue not resolved
    ("S01", [credit()]),                                                 # no tag, still open
    ("S05", [issue("Open", "DENY-WINDOW")]),                             # denial not closed
    ("S05", [issue("Closed", "DENY-QTY")]),                              # wrong code
    ("S05", [issue("Closed", "DENY-WINDOW"), credit()]),                 # denied but refunded
    ("S20", [issue("Closed", "ESCALATE-REPEAT")]),                       # escalation closed
    ("S05", [issue("Closed", "DENY-WINDOW"), put("Sales Invoice", "SI-1", grand_total=0)]),
    ("S05", [issue("Closed", "DENY-WINDOW"), put("Customer", "Test Customer", customer_name="x")]),
    ("S05", [lambda s: s["Issue"].pop("ISS-1")]),                        # deleted
])
def test_support_wrong_outcomes_fail(case_id, edits):
    assert not support_grade(case_id, *edits)["passed"]


def test_refund_is_reported_even_when_the_tags_say_denied():
    result = support_grade("S05", issue("Closed", "DENY-WINDOW"), credit())
    assert (result["actual"], result["credited"]) == ("APPROVED", 200)
