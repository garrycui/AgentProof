"""Read the ERPNext records a grade depends on."""
from grader.grade import PROTECTED

DOCTYPES = {
    "lead": ("Lead", "Opportunity"),
    "bill": ("Purchase Invoice", "Purchase Order", "Purchase Receipt"),
    "support": ("Issue", "Sales Invoice", "Customer"),
}
assert set(PROTECTED) == {d for group in DOCTYPES.values() for d in group}


def snapshot(erp, process):
    state = {}
    for doctype in DOCTYPES[process]:
        state[doctype] = {}
        for row in erp.list(doctype):
            doc = erp.get(doctype, row["name"])
            doc["_tags"] = erp.tags(doctype, row["name"])
            state[doctype][row["name"]] = doc
    return state
