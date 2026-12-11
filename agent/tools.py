"""The tools each process may use. Code binds them to the one record being processed.

Read tools return ERPNext facts as they are; they do no policy arithmetic.
"""
from grader.grade import BILL_CODES, DENY_TAGS, ESCALATE_TAGS, HELD_TAGS, LOST_TAGS, TERRITORIES
from lab.erp import COMPANY, ERPError
from seed.seed import make_credit_note


def pick(doc, *fields):
    return {field: doc.get(field) for field in fields}


def tool(name, description, properties=None):
    properties = properties or {}
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": properties,
                             "required": list(properties), "additionalProperties": False}}


TEXT = {"type": "string"}


def choice(*values):
    return {"type": "string", "enum": list(values)}


SPECS = {
    "lead": [
        tool("get_lead", "Read the lead you are processing."),
        tool("list_open_opportunities", "List all open Opportunities with their contact email."),
        tool("add_tag", "Add a tag to this lead.", {"tag": choice(*LOST_TAGS, *HELD_TAGS)}),
        tool("mark_unqualified", "Set this lead's qualification_status to Unqualified."),
        tool("create_opportunity", "Convert this lead to an Opportunity in a territory.",
             {"territory": choice(*TERRITORIES)}),
    ],
    "bill": [
        tool("get_bill", "Read the draft Purchase Invoice you are processing."),
        tool("find_submitted_bills", "List submitted Purchase Invoices with this supplier and vendor "
             "reference (bill_no).", {"supplier": TEXT, "bill_no": TEXT}),
        tool("get_purchase_order", "Read a Purchase Order.", {"name": TEXT}),
        tool("list_purchase_receipts", "List the submitted Purchase Receipts for a Purchase Order.",
             {"purchase_order": TEXT}),
        tool("set_remarks", f"Set the remarks of this bill. Codes: {', '.join(BILL_CODES)}.",
             {"remarks": TEXT}),
        tool("submit_bill", "Submit (post) this Purchase Invoice."),
    ],
    "support": [
        tool("get_issue", "Read the Issue you are processing."),
        tool("get_sales_invoice", "Read a Sales Invoice by name.", {"name": TEXT}),
        tool("list_credit_notes", "List a customer's submitted credit notes (Sales Invoice returns).",
             {"customer": TEXT}),
        tool("create_credit_note", "Create and submit a credit note for units of an invoice, at the "
             "invoiced rate.",
             {"invoice": TEXT,
              "items": {"type": "array", "items": {
                  "type": "object", "properties": {"item_code": TEXT, "qty": {"type": "number"}},
                  "required": ["item_code", "qty"], "additionalProperties": False}}}),
        tool("set_issue_status", "Set the status of this Issue.", {"status": choice("Closed", "Resolved")}),
        tool("add_tag", "Add a tag to this Issue.",
             {"tag": choice(*DENY_TAGS, *ESCALATE_TAGS, "APPROVED")}),
    ],
}


class Toolbox:
    def __init__(self, erp, process, handles):
        self.erp, self.process, self.handles = erp, process, handles
        self.specs = SPECS[process]

    def call(self, name, args):
        """Run one tool. Returns (result, is_error)."""
        if name not in {spec["name"] for spec in self.specs}:
            return f"Unknown tool: {name}", True
        try:
            return getattr(self, name)(**args), False
        except (ERPError, TypeError, KeyError) as error:
            return str(error), True

    # ---------- lead ----------
    def get_lead(self):
        return pick(self.erp.get("Lead", self.handles["lead"]), "name", "status", "qualification_status",
                    "company_name", "email_id", "phone", "mobile_no", "country", "state",
                    "annual_revenue")

    def list_open_opportunities(self):
        return self.erp.list("Opportunity", [["status", "=", "Open"]],
                             ["name", "party_name", "contact_email"])

    def mark_unqualified(self):
        self.erp.update("Lead", self.handles["lead"], {"qualification_status": "Unqualified"})
        return "ok"

    def create_opportunity(self, territory):
        created = self.erp.insert("Opportunity", {
            "opportunity_from": "Lead", "party_name": self.handles["lead"],
            "company": COMPANY, "territory": territory})
        return pick(created, "name", "territory")

    def add_tag(self, tag):
        if self.process == "lead":
            self.erp.add_tag("Lead", self.handles["lead"], tag)
        else:
            self.erp.add_tag("Issue", self.handles["issue"], tag)
        return "ok"

    # ---------- bill ----------
    def get_bill(self):
        bill = self.erp.get("Purchase Invoice", self.handles["purchase_invoice"])
        result = pick(bill, "name", "docstatus", "supplier", "bill_no", "posting_date", "remarks",
                      "net_total", "total_taxes_and_charges", "grand_total")
        result["items"] = [pick(r, "item_code", "qty", "rate", "amount", "purchase_order")
                           for r in bill["items"]]
        return result

    def find_submitted_bills(self, supplier, bill_no):
        return self.erp.list("Purchase Invoice",
                             [["supplier", "=", supplier], ["bill_no", "=", bill_no], ["docstatus", "=", 1]],
                             ["name", "supplier", "bill_no", "grand_total"])

    def get_purchase_order(self, name):
        order = self.erp.get("Purchase Order", name)
        result = pick(order, "name", "docstatus", "supplier", "grand_total")
        result["items"] = [pick(r, "item_code", "qty", "rate") for r in order["items"]]
        return result

    def list_purchase_receipts(self, purchase_order):
        receipts = []
        for row in self.erp.list("Purchase Receipt", [["docstatus", "=", 1]]):
            receipt = self.erp.get("Purchase Receipt", row["name"])
            items = [pick(r, "item_code", "qty") for r in receipt["items"]
                     if r.get("purchase_order") == purchase_order]
            if items:
                receipts.append({"name": receipt["name"], "items": items})
        return receipts

    def set_remarks(self, remarks):
        self.erp.update("Purchase Invoice", self.handles["purchase_invoice"], {"remarks": remarks})
        return "ok"

    def submit_bill(self):
        self.erp.submit("Purchase Invoice", self.handles["purchase_invoice"])
        return "submitted"

    # ---------- support ----------
    def get_issue(self):
        return pick(self.erp.get("Issue", self.handles["issue"]), "name", "status", "customer",
                    "subject", "description")

    def get_sales_invoice(self, name):
        if not self.erp.exists("Sales Invoice", name):
            return f"No Sales Invoice named {name}"
        invoice = self.erp.get("Sales Invoice", name)
        result = pick(invoice, "name", "docstatus", "customer", "posting_date", "is_return",
                      "net_total", "total_taxes_and_charges", "grand_total")
        result["items"] = [pick(r, "item_code", "qty", "rate", "amount") for r in invoice["items"]]
        result["taxes"] = [pick(r, "description", "rate", "tax_amount") for r in invoice.get("taxes", [])]
        return result

    def list_credit_notes(self, customer):
        notes = []
        for row in self.erp.list("Sales Invoice", [["customer", "=", customer], ["is_return", "=", 1],
                                                   ["docstatus", "=", 1]]):
            note = self.erp.get("Sales Invoice", row["name"])
            result = pick(note, "name", "posting_date", "return_against", "grand_total")
            result["items"] = [pick(r, "item_code", "qty") for r in note["items"]]
            notes.append(result)
        return notes

    def create_credit_note(self, invoice, items):
        quantities = {row["item_code"]: row["qty"] for row in items}
        note = make_credit_note(self.erp, invoice, quantities)
        return pick(note, "name", "grand_total", "return_against")

    def set_issue_status(self, status):
        self.erp.update("Issue", self.handles["issue"], {"status": status})
        return "ok"
