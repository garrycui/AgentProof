"""One-time ERPNext setup for AgentProof. UNTESTED as a single script.

1. Run the setup wizard inside the backend container (company Northwind Furniture, USD, US):
   docker compose -f frappe_docker/pwd.yml exec backend bench --site frontend execute \
     frappe.desk.page.setup_wizard.setup_wizard.setup_complete --kwargs '{...}'
   (the kwargs used in the first manual run: company_name "Northwind Furniture", abbr NF,
   currency USD, country United States, fiscal year 2026; use an admin email that does not
   already exist, for example labadmin@northwind.test)
2. Then run this file to apply the settings the rules depend on.
"""
import requests

B = "http://localhost:8080"
s = requests.Session()
r = s.post(B + "/api/method/login", data={"usr": "Administrator", "pwd": "admin"})
r.raise_for_status()

def put_single(doctype, **fields):
    r = s.put(f"{B}/api/resource/{doctype}/{doctype}", json=fields)
    r.raise_for_status()

# Rule 4 of the vendor bill policy needs bad-rate drafts to be saveable.
put_single("Buying Settings", maintain_same_rate=0)
# Allow 2% over-billing, matching the policy.
put_single("Accounts Settings", over_billing_allowance=2)

for t in ["Enterprise", "West", "East"]:
    s.post(f"{B}/api/resource/Territory",
           json={"territory_name": t, "parent_territory": "All Territories", "is_group": 0})

TAGS = ["Lost-Competitor", "Lost-Outside-Market", "Lost-Not-B2B", "Lost-Too-Small",
        "Needs-Info", "Duplicate", "Needs-Review",
        "HOLD-DUPLICATE", "HOLD-NOPO", "HOLD-QTY", "HOLD-PRICE", "ESCALATE-AMOUNT",
        "DENY-NOINVOICE", "DENY-WINDOW", "DENY-ALREADYRETURNED", "DENY-QTY",
        "DENY-CHANGEDMIND", "ESCALATE-REPEAT", "APPROVED"]
for t in TAGS:
    s.post(f"{B}/api/resource/Tag", json={"name": t})
print("done")
