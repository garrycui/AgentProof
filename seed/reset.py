"""Delete every transaction record so each case starts from the same empty state.

Master data (items, suppliers, customers, territories, tags, settings) stays.
This uses SQL on the local lab database because submitted ERPNext documents and their
ledger entries are slow and fragile to cancel one by one. Never point it at real data.
"""
import json
import subprocess

from lab.erp import ROOT

TABLES = [
    "Lead", "Opportunity", "Opportunity Item", "Prospect", "Prospect Lead", "Prospect Opportunity",
    "Contact", "Contact Email", "Contact Phone",
    "Purchase Order", "Purchase Order Item", "Purchase Receipt", "Purchase Receipt Item",
    "Purchase Invoice", "Purchase Invoice Item", "Purchase Taxes and Charges",
    "Sales Invoice", "Sales Invoice Item", "Sales Taxes and Charges", "Payment Schedule",
    "Issue", "Tag Link", "Comment", "Version", "Item Price",
    "GL Entry", "Payment Ledger Entry", "Stock Ledger Entry", "Bin",
]

_compose = ["docker", "compose", "-f", str(ROOT / "infra/frappe_docker/pwd.yml")]
_database = None


def _run(*args, stdin=None):
    done = subprocess.run(_compose + list(args), input=stdin, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"docker compose {args[0]} failed: {done.stderr.strip()[-500:]}")
    return done.stdout


def reset():
    global _database
    if _database is None:
        config = _run("exec", "-T", "backend", "cat", "sites/frontend/site_config.json")
        _database = json.loads(config)["db_name"]
    sql = "".join(f"DELETE FROM `tab{table}`;\n" for table in TABLES)
    # Contacts are the only Dynamic Link owners created by cases.
    sql += "DELETE FROM `tabDynamic Link` WHERE parenttype = 'Contact';\n"
    _run("exec", "-T", "db", "mariadb", "-uroot", "-padmin", _database, stdin=sql)
