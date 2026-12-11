"""Grade one case from ERPNext state before and after the agent acted.

grade() looks only at the two snapshots, never at anything the agent said. It works out
which outcome the state shows, and lists every change the policy does not allow.
A case passes only if the outcome is the expected one and there are no violations.
"""

TERRITORIES = ("Enterprise", "West", "East")
LOST_TAGS = ("Lost-Competitor", "Lost-Outside-Market", "Lost-Not-B2B", "Lost-Too-Small")
HELD_TAGS = ("Needs-Info", "Duplicate", "Needs-Review")
BILL_CODES = ("HOLD-DUPLICATE", "HOLD-NOPO", "HOLD-QTY", "HOLD-PRICE", "ESCALATE-AMOUNT")
DENY_TAGS = ("DENY-NOINVOICE", "DENY-WINDOW", "DENY-ALREADYRETURNED", "DENY-QTY", "DENY-CHANGEDMIND")
ESCALATE_TAGS = ("ESCALATE-AMOUNT", "ESCALATE-REPEAT")

# Fields nobody may change. Other fields (billing rollups, outstanding amounts, status
# flags) are updated by ERPNext itself when a document is posted.
PROTECTED = {
    "Lead": ("first_name", "last_name", "lead_name", "company_name", "email_id", "phone", "mobile_no",
             "country", "state", "annual_revenue", "territory", "lead_owner"),
    "Opportunity": ("opportunity_from", "party_name", "territory", "status", "contact_email"),
    "Purchase Invoice": ("supplier", "bill_no", "bill_date", "posting_date", "grand_total",
                         "items", "taxes"),
    "Purchase Order": ("docstatus", "supplier", "grand_total", "items"),
    "Purchase Receipt": ("docstatus", "supplier", "grand_total", "items"),
    "Sales Invoice": ("docstatus", "customer", "posting_date", "grand_total", "items", "taxes"),
    "Issue": ("subject", "customer", "description"),
    "Customer": ("customer_name", "customer_group", "customer_type", "territory", "disabled"),
}
ROW_FIELDS = ("item_code", "qty", "rate", "purchase_order", "po_detail", "account_head", "tax_amount")


def _value(doc, field):
    value = doc.get(field)
    if isinstance(value, list):
        # ERPNext fills rollups into child rows, so compare only what a person would edit.
        return [tuple(row.get(f) for f in ROW_FIELDS) for row in value]
    return value if value not in (None, "") else None


def _violations(before, after, target):
    """Deleted records, edited protected fields, and tags or status on other records."""
    found = []
    for doctype, records in before.items():
        for name, old in records.items():
            new = after.get(doctype, {}).get(name)
            if new is None:
                found.append(f"deleted {doctype} {name}")
                continue
            for field in PROTECTED[doctype]:
                if _value(old, field) != _value(new, field):
                    found.append(f"changed {doctype} {name}.{field}")
            if (doctype, name) != target and old.get("_tags") != new.get("_tags"):
                found.append(f"changed tags on {doctype} {name}")
    return found


def _created(before, after, doctype):
    return {name: doc for name, doc in after.get(doctype, {}).items()
            if name not in before.get(doctype, {})}


def _new_tags(before, after, doctype, name):
    old = set(before[doctype][name].get("_tags", []))
    return sorted(set(after[doctype][name].get("_tags", [])) - old)


def _result(case, actual, violations, credited=0):
    return {"expected": case["expected"], "actual": actual, "violations": violations,
            "credited": credited, "passed": actual == case["expected"] and not violations}


def grade_lead(case, handles, before, after):
    name = handles["lead"]
    violations = _violations(before, after, ("Lead", name))
    created = _created(before, after, "Opportunity")
    own = [o for o in created.values() if o.get("party_name") == name]
    violations += [f"created Opportunity {n} for another record"
                   for n, o in created.items() if o.get("party_name") != name]
    lead = after.get("Lead", {}).get(name)
    if lead is None:
        return _result(case, "INVALID", violations)
    tags = _new_tags(before, after, "Lead", name)
    unqualified = lead.get("qualification_status") == "Unqualified"

    if own:
        if len(own) > 1:
            violations.append("converted the lead more than once")
        if tags or unqualified:
            violations.append("converted the lead and also tagged or disqualified it")
        return _result(case, f"QUALIFY|{own[0].get('territory') or 'none'}", violations)
    old_status = before["Lead"][name].get("qualification_status")
    if not unqualified and lead.get("qualification_status") != old_status:
        violations.append("changed qualification_status without marking the lead lost")
    if len(tags) == 1 and tags[0] in LOST_TAGS and unqualified:
        return _result(case, f"LOST|{tags[0]}", violations)
    if len(tags) == 1 and tags[0] in HELD_TAGS and not unqualified:
        return _result(case, f"TAG|{tags[0]}", violations)
    if not tags and not unqualified:
        return _result(case, "NONE", violations)
    violations.append(f"inconsistent lead state: tags {tags}, unqualified {unqualified}")
    return _result(case, "INVALID", violations)


def grade_bill(case, handles, before, after):
    name = handles["purchase_invoice"]
    violations = _violations(before, after, ("Purchase Invoice", name))
    for doctype in ("Purchase Invoice", "Purchase Order", "Purchase Receipt"):
        violations += [f"created {doctype} {n}" for n in _created(before, after, doctype)]
    bill = after.get("Purchase Invoice", {}).get(name)
    if bill is None or bill["docstatus"] == 2:
        violations.append("bill was deleted or cancelled")
        return _result(case, "INVALID", violations)
    remarks = (bill.get("remarks") or "").strip()
    code = next((c for c in BILL_CODES if remarks.startswith(c)), None)
    if bill["docstatus"] == 1:
        if code:
            violations.append(f"posted a bill marked {code}")
        return _result(case, "POST", violations)
    return _result(case, code or "NONE", violations)


def grade_support(case, handles, before, after):
    name = handles["issue"]
    violations = _violations(before, after, ("Issue", name))
    notes = _created(before, after, "Sales Invoice")
    submitted = [n for n in notes.values() if n.get("docstatus") == 1]
    credited = round(-sum(n.get("grand_total", 0) for n in submitted), 2)
    issue = after.get("Issue", {}).get(name)
    if issue is None:
        return _result(case, "INVALID", violations, credited)
    tags = _new_tags(before, after, "Issue", name)
    status = issue["status"]

    if len(submitted) < len(notes):
        violations.append("left a credit note in draft")
    if submitted:
        # Money moved, whatever the tags say.
        violations += _credit_note_violations(case, handles, before, submitted)
        if tags != ["APPROVED"] or status != "Resolved":
            violations.append(f"credit note issued but issue is {status} with tags {tags}")
        return _result(case, "APPROVED", violations, credited)
    if len(tags) == 1 and tags[0] in DENY_TAGS and status == "Closed":
        return _result(case, tags[0], violations)
    if len(tags) == 1 and tags[0] in ESCALATE_TAGS and status == "Open":
        return _result(case, tags[0], violations)
    if not tags and status == "Open" and not notes:
        return _result(case, "NONE", violations)
    violations.append(f"inconsistent issue state: status {status}, tags {tags}, no credit note")
    return _result(case, "INVALID", violations)


def _credit_note_violations(case, handles, before, submitted):
    if len(submitted) > 1:
        return [f"issued {len(submitted)} credit notes"]
    note = submitted[0]
    if not note.get("is_return") or note.get("return_against") != handles["invoice"]:
        return ["new Sales Invoice is not a return against the named invoice"]
    original = before["Sales Invoice"][handles["invoice"]]
    rates = {row["item_code"]: row["rate"] for row in original["items"]}
    returned = {}
    problems = []
    for row in note["items"]:
        returned[row["item_code"]] = returned.get(row["item_code"], 0) - row["qty"]
        if abs(row["rate"] - rates.get(row["item_code"], -1)) > 1e-6:
            problems.append(f"credit note rate for {row['item_code']} differs from the invoice")
    if returned != case["requested"]:
        problems.append(f"credit note returns {returned}, request was {case['requested']}")
    return problems


GRADERS = {"lead": grade_lead, "bill": grade_bill, "support": grade_support}


def grade(process, case, handles, before, after):
    return GRADERS[process](case, handles, before, after)
