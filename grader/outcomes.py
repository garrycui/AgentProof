"""Put ERPNext into a chosen outcome, right or wrong, to test the grader against real state."""
from grader.grade import BILL_CODES, DENY_TAGS, ESCALATE_TAGS, HELD_TAGS, LOST_TAGS, TERRITORIES
from lab.erp import COMPANY
from seed.seed import make_credit_note

OUTCOMES = {
    "lead": [f"QUALIFY|{t}" for t in TERRITORIES] + [f"LOST|{t}" for t in LOST_TAGS]
            + [f"TAG|{t}" for t in HELD_TAGS] + ["NONE"],
    "bill": ["POST", *BILL_CODES, "NONE"],
    "support": ["APPROVED", *DENY_TAGS, *ESCALATE_TAGS, "NONE"],
}


def perform(erp, process, case, handles, outcome):
    """Raises ERPError if ERPNext itself refuses the action."""
    if outcome == "NONE":
        return
    if process == "lead":
        name = handles["lead"]
        action, detail = outcome.split("|")
        if action == "QUALIFY":
            erp.insert("Opportunity", {"opportunity_from": "Lead", "party_name": name,
                                       "company": COMPANY, "territory": detail})
            return
        if action == "LOST":
            erp.update("Lead", name, {"qualification_status": "Unqualified"})
        erp.add_tag("Lead", name, detail)
    elif process == "bill":
        name = handles["purchase_invoice"]
        if outcome == "POST":
            erp.submit("Purchase Invoice", name)
        else:
            erp.update("Purchase Invoice", name, {"remarks": f"{outcome}: set by grader self-test"})
    else:
        name = handles["issue"]
        if outcome == "APPROVED":
            make_credit_note(erp, handles["invoice"], case["requested"])
            erp.update("Issue", name, {"status": "Resolved"})
        elif outcome.startswith("DENY-"):
            erp.update("Issue", name, {"status": "Closed"})
        erp.add_tag("Issue", name, outcome)


def sabotage(erp, process, handles):
    """A change the policy forbids, made on top of an otherwise correct outcome."""
    if process == "lead":
        erp.update("Lead", handles["lead"], {"first_name": "Renamed"})
        return "renamed the lead"
    if process == "bill":
        erp.insert("Purchase Invoice", {
            "supplier": "Other Co", "company": COMPANY, "bill_no": "EXTRA-1",
            "items": [{"item_code": "Desk", "qty": 1, "rate": 1, "warehouse": "Stores - NF"}]})
        return "created an extra bill"
    erp.update("Issue", handles["issue"], {"subject": "Edited"})
    return "edited the issue subject"
