"""One-time ERPNext setup for AgentProof. Safe to run again.

Runs the setup wizard (company Northwind Furniture, USD, United States), applies the
settings the rules depend on, then reads everything back and fails if anything is missing.

Usage: python infra/setup_erpnext.py   (after infra/start_erpnext.sh)
"""
import sys
from datetime import date

import requests

BASE = "http://localhost:8080"
COMPANY = "Northwind Furniture"
SETTINGS = {
    # Rule 4 of the vendor bill policy needs bad-rate drafts to be saveable.
    "Buying Settings": {"maintain_same_rate": 0},
    # Allow 2% over-billing, matching the policy.
    "Accounts Settings": {"over_billing_allowance": 2},
}
TERRITORIES = ["Enterprise", "West", "East"]
TAGS = ["Lost-Competitor", "Lost-Outside-Market", "Lost-Not-B2B", "Lost-Too-Small",
        "Needs-Info", "Duplicate", "Needs-Review",
        "HOLD-DUPLICATE", "HOLD-NOPO", "HOLD-QTY", "HOLD-PRICE", "ESCALATE-AMOUNT",
        "DENY-NOINVOICE", "DENY-WINDOW", "DENY-ALREADYRETURNED", "DENY-QTY",
        "DENY-CHANGEDMIND", "ESCALATE-REPEAT", "APPROVED"]
# Last year and next year too, so back-dated invoices and runs across New Year still post.
YEARS = [date.today().year + offset for offset in (-1, 0, 1)]

session = requests.Session()


def call(method, path, **kwargs):
    response = session.request(method, BASE + path, timeout=600, **kwargs)
    if not response.ok:
        sys.exit(f"{method} {path} failed with HTTP {response.status_code}:\n{response.text[:2000]}")
    return response.json()


def listing(doctype, fields=("name",)):
    params = {"fields": str(list(fields)).replace("'", '"'), "limit_page_length": 0}
    return call("GET", f"/api/resource/{doctype}", params=params)["data"]


def names(doctype):
    return {row["name"] for row in listing(doctype)}


def single(doctype):
    return call("GET", f"/api/resource/{doctype}/{doctype}")["data"]


def run_setup_wizard():
    if COMPANY in names("Company"):
        print("Setup wizard: already done")
        return
    print("Setup wizard: running (a few minutes)...")
    year = date.today().year
    args = {
        "language": "English",
        "country": "United States",
        "timezone": "America/New_York",
        "currency": "USD",
        "company_name": COMPANY,
        "company_abbr": "NF",
        "chart_of_accounts": "Standard",
        "fy_start_date": f"{year}-01-01",
        "fy_end_date": f"{year}-12-31",
        "enable_telemetry": 0,
    }
    result = call("POST", "/api/method/frappe.desk.page.setup_wizard.setup_wizard.setup_complete",
                  json={"args": args})
    if result.get("message", {}).get("status") != "ok":
        sys.exit(f"Setup wizard did not report ok: {result}")


def apply_settings():
    for doctype, fields in SETTINGS.items():
        call("PUT", f"/api/resource/{doctype}/{doctype}", json=fields)

    existing = names("Fiscal Year")
    for year in YEARS:
        if str(year) not in existing:
            call("POST", "/api/resource/Fiscal Year", json={
                "year": str(year),
                "year_start_date": f"{year}-01-01",
                "year_end_date": f"{year}-12-31",
            })

    existing = names("Territory")
    for territory in TERRITORIES:
        if territory not in existing:
            call("POST", "/api/resource/Territory", json={
                "territory_name": territory,
                "parent_territory": "All Territories",
                "is_group": 0,
            })

    existing = names("Tag")
    for tag in TAGS:
        if tag not in existing:
            call("POST", "/api/resource/Tag", json={"name": tag})


def verify():
    """Read the state back from ERPNext. A write that was silently ignored fails here."""
    problems = []

    def check(label, ok, actual):
        print(f"  [{'ok' if ok else 'FAIL'}] {label}: {actual}")
        if not ok:
            problems.append(label)

    print("Verification (read back from ERPNext):")
    company = call("GET", f"/api/resource/Company/{COMPANY}")["data"]
    actual = (company["abbr"], company["default_currency"], company["country"])
    check("Company", actual == ("NF", "USD", "United States"), actual)

    for doctype, fields in SETTINGS.items():
        doc = single(doctype)
        for field, wanted in fields.items():
            check(f"{doctype}.{field}", doc.get(field) == wanted, doc.get(field))

    for doctype, wanted in [("Fiscal Year", [str(y) for y in YEARS]),
                            ("Territory", TERRITORIES), ("Tag", TAGS)]:
        missing = sorted(set(wanted) - names(doctype))
        check(doctype, not missing, f"{len(wanted) - len(missing)}/{len(wanted)} present"
              + (f", missing {missing}" if missing else ""))

    if problems:
        sys.exit(f"Setup incomplete: {problems}")
    print("Setup complete.")


if __name__ == "__main__":
    call("POST", "/api/method/login", data={"usr": "Administrator", "pwd": "admin"})
    run_setup_wizard()
    apply_settings()
    verify()
