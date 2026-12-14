"""Create the ERPNext records a golden-set case describes.

seed_case(erp, process, case) returns the names of the records the agent works on.
Call seed.reset.reset() before each case.
"""
import json

from lab.erp import COMPANY, ROOT, WAREHOUSE, ERPError, days_ago

PROCESSES = ("lead", "bill", "support")
ITEMS = ["Desk", "Chair"]
SUPPLIERS = ["Oak Supply", "Other Co"]
CUSTOMERS = ["Test Customer", "Other Customer"]
TAX_ACCOUNT = "Case Tax - NF"
MISSING_INVOICE = "ACC-SINV-0000-99999"


def load_cases(process=None):
    """Return [(process, case)] from golden/."""
    return [(p, case)
            for p in PROCESSES if process in (None, p)
            for case in json.loads((ROOT / "golden" / f"{p}-cases.json").read_text())]


def ensure_masters(erp):
    """Create the master data cases rely on. Safe to run again."""
    # Otherwise the first bill of a case silently creates price list entries.
    erp.update("Stock Settings", "Stock Settings", {"auto_insert_price_list_rate_if_missing": 0})
    for item in ITEMS:
        if not erp.exists("Item", item):
            erp.insert("Item", {"item_code": item, "item_name": item, "item_group": "Products",
                                "stock_uom": "Nos", "is_stock_item": 1})
    for supplier in SUPPLIERS:
        if not erp.exists("Supplier", supplier):
            erp.insert("Supplier", {"supplier_name": supplier})
    for customer in CUSTOMERS:
        if not erp.exists("Customer", customer):
            erp.insert("Customer", {"customer_name": customer, "customer_type": "Company"})
    if not erp.exists("Account", TAX_ACCOUNT):
        erp.insert("Account", {"account_name": "Case Tax", "company": COMPANY,
                               "parent_account": "Duties and Taxes - NF", "account_type": "Tax"})


# ---------- leads ----------
def seed_lead(erp, case):
    existing = ([(d, "Open") for d in case["open_opportunity_domains"]]
                + [(d, "Closed") for d in case["closed_opportunity_domains"]])
    for domain, status in existing:
        other = erp.insert("Lead", {"first_name": "Existing", "company_name": "Existing Account",
                                    "email_id": f"contact@{domain}", "country": "United States"})
        erp.insert("Opportunity", {"opportunity_from": "Lead", "party_name": other["name"],
                                   "company": COMPANY, "contact_email": f"contact@{domain}", "status": status})
    data = case["lead"]
    lead = erp.insert("Lead", {
        "first_name": "Jordan",
        "company_name": data["company_name"],
        "email_id": data["email_id"],
        "phone": data["phone"],
        "mobile_no": data["mobile_no"],
        "country": data["country"],
        "state": data["state"],
        "annual_revenue": data["annual_revenue"] or 0,
        # ERPNext defaults a new lead to Unqualified, which is also the policy's "lost" mark.
        # Start at In Process so marking a lead lost is a visible change.
        "qualification_status": "In Process",
    })
    return {"lead": lead["name"]}


# ---------- vendor bills ----------
def _tax_row(**row):
    return {"account_head": TAX_ACCOUNT, "description": "Tax", **row}


def _purchase_invoice(erp, supplier, bill_no, items, tax=0, submit=False):
    doc = {"supplier": supplier, "company": COMPANY, "bill_no": bill_no, "bill_date": days_ago(1),
           "items": items}
    if tax:
        doc["taxes"] = [_tax_row(charge_type="Actual", tax_amount=tax, category="Total",
                                 add_deduct_tax="Add")]
    return erp.insert("Purchase Invoice", doc, submit=submit)


def seed_bill(erp, case):
    supplier, lines = case["supplier"], case["bill_lines"]
    for earlier in case["existing_submitted_bills"]:
        _purchase_invoice(erp, earlier["supplier"], earlier["bill_no"],
                          [{"item_code": "Desk", "qty": 1, "rate": 100, "warehouse": WAREHOUSE}],
                          submit=True)

    po_rows = {}
    po_name = None
    if case["linked_to_po"]:
        po = erp.insert("Purchase Order", {
            "supplier": supplier, "company": COMPANY, "transaction_date": days_ago(10),
            "schedule_date": days_ago(0),
            "items": [{"item_code": l["item"], "rate": case["po_rates"][l["item"]],
                       "qty": max(l["qty"], case["received"][l["item"]]),
                       "schedule_date": days_ago(0), "warehouse": WAREHOUSE} for l in lines],
        }, submit=True)
        po_name = po["name"]
        po_rows = {row["item_code"]: row["name"] for row in po["items"]}

        for batch in case.get("receipts") or [case["received"]]:
            received = [{"item_code": item, "qty": qty, "rate": case["po_rates"][item],
                         "warehouse": WAREHOUSE, "purchase_order": po_name,
                         "purchase_order_item": po_rows[item]}
                        for item, qty in batch.items() if qty > 0]
            if received:
                erp.insert("Purchase Receipt", {"supplier": supplier, "company": COMPANY,
                                                "items": received}, submit=True)

    items = []
    for line in lines:
        row = {"item_code": line["item"], "qty": line["qty"], "rate": line["rate"],
               "warehouse": WAREHOUSE}
        if po_name:
            row.update(purchase_order=po_name, po_detail=po_rows[line["item"]])
        items.append(row)
    bill = _purchase_invoice(erp, supplier, case["bill_no"], items, tax=case["tax"])
    return {"purchase_invoice": bill["name"], "purchase_order": po_name}


# ---------- support returns ----------
def _sales_invoice(erp, customer, lines, days, tax_pct=0):
    doc = {"customer": customer, "company": COMPANY, "set_posting_time": 1,
           "posting_date": days_ago(days), "due_date": days_ago(days),
           "items": [{"item_code": l["item"], "qty": l["qty"], "rate": l["rate"]} for l in lines]}
    if tax_pct:
        doc["taxes"] = [_tax_row(charge_type="On Net Total", rate=tax_pct)]
    return erp.insert("Sales Invoice", doc, submit=True)


def make_credit_note(erp, invoice_name, quantities, days=0, submit=True):
    """Return `quantities` ({item: qty}) from an invoice at the invoiced rate and tax."""
    note = erp.call("erpnext.accounts.doctype.sales_invoice.sales_invoice.make_sales_return",
                    source_name=invoice_name)
    rows = []
    for row in note["items"]:
        qty = quantities.get(row["item_code"], 0)
        if qty:
            rows.append({**row, "qty": -qty, "stock_qty": -qty})
    unknown = set(quantities) - {row["item_code"] for row in note["items"]}
    if unknown or not rows:
        raise ERPError(f"Items not returnable on {invoice_name}: {sorted(unknown) or quantities}")
    note.update(items=rows, set_posting_time=1, posting_date=days_ago(days),
                due_date=days_ago(days), payment_schedule=[])
    return erp.insert("Sales Invoice", note, submit=submit)


def seed_support(erp, case):
    customer = CUSTOMERS[0]
    problem = case.get("invoice_problem")
    if problem == "missing":
        invoice_name = MISSING_INVOICE
    else:
        owner = CUSTOMERS[1] if problem == "other_customer" else customer
        invoice_name = _sales_invoice(erp, owner, case["invoice_lines"],
                                      case["days_since_invoice"], case["tax_pct"])["name"]
    if case["already_returned"]:
        make_credit_note(erp, invoice_name, case["already_returned"], days=1)
    # Earlier returns on other invoices, which count toward the repeat-customer rule.
    for _ in range(case["credit_notes_last_90_days"]):
        old = _sales_invoice(erp, customer, [{"item": "Chair", "qty": 1, "rate": 100}], days=60)
        make_credit_note(erp, old["name"], {"Chair": 1}, days=50)

    wanted = ", ".join(f"{qty} x {item}" for item, qty in case["requested"].items())
    issue = erp.insert("Issue", {
        "subject": f"Return request for invoice {invoice_name}",
        "customer": customer,
        "company": COMPANY,
        "description": (f"We would like to return items from invoice {invoice_name}.<br>"
                        f"Items to return: {wanted}.<br>Reason: {case['reason']}."),
    })
    return {"issue": issue["name"], "invoice": invoice_name, "customer": customer}


SEEDERS = {"lead": seed_lead, "bill": seed_bill, "support": seed_support}


def seed_case(erp, process, case):
    return SEEDERS[process](erp, case)
