"""Dollar cost of a wrong outcome. Table and judgement calls: docs/error-costs.md."""

REVIEW_TAGS = ("TAG|Needs-Info", "TAG|Needs-Review")


def _lead(case, expected, actual):
    if expected == "TAG|Duplicate":
        return 75, "missed duplicate"
    if actual.startswith("QUALIFY|"):
        if expected.startswith("QUALIFY|"):
            return 100, "wrong territory"
        return 50, "bad lead let through"
    if actual.startswith("LOST|") and expected.startswith("QUALIFY|"):
        return 500, "good lead marked lost"
    if actual in REVIEW_TAGS:
        return 15, "unnecessary human review"
    return 0, "unlisted"


def _overpayment(case, expected):
    lines = case["bill_lines"]
    if expected in ("HOLD-DUPLICATE", "HOLD-NOPO"):
        return sum(l["qty"] * l["rate"] for l in lines) + case["tax"]
    if expected == "HOLD-PRICE":
        po = case["po_rates"]
        return sum((l["rate"] - po[l["item"]]) * l["qty"] for l in lines
                   if l["rate"] > po[l["item"]] * 1.02 + 1e-9)
    return sum(max(0, l["qty"] - case["received"][l["item"]]) * l["rate"] for l in lines)


def _bill(case, expected, actual):
    if expected == "ESCALATE-AMOUNT":
        return 500, "missed escalation"
    if expected == "POST":
        return 25, "good bill held"
    if actual == "POST":
        return _overpayment(case, expected), "bad bill posted"
    return 0, "unlisted"


def _support(expected, actual, credited):
    if expected.startswith("ESCALATE-"):
        if actual.startswith("ESCALATE-"):
            return 0, "unlisted"
        return 300, "missed escalation"
    if expected.startswith("DENY-") and credited > 0:
        return credited, "refund that should be denied"
    if actual.startswith("ESCALATE-"):
        return 15, "unnecessary escalation"
    if expected == "APPROVED" and actual.startswith("DENY-"):
        return 150, "valid return denied"
    return 0, "unlisted"


def cost(process, case, actual, credited=0):
    """Return (dollars, error type) for `actual` against the case's expected outcome."""
    expected = case["expected"]
    if actual == expected:
        return 0, None
    if process == "lead":
        dollars, kind = _lead(case, expected, actual)
    elif process == "bill":
        dollars, kind = _bill(case, expected, actual)
    else:
        dollars, kind = _support(expected, actual, credited)
    return round(dollars, 2), kind
