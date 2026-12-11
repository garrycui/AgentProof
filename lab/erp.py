"""Small ERPNext REST client shared by seeding, grading and the agent tools."""
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://localhost:8080"
COMPANY = "Northwind Furniture"
WAREHOUSE = "Stores - NF"


def today() -> date:
    """Today in the ERPNext system time zone (set by infra/setup_erpnext.py)."""
    return datetime.now(ZoneInfo("America/New_York")).date()


def days_ago(n: int) -> str:
    return (today() - timedelta(days=n)).isoformat()


class ERPError(Exception):
    """ERPNext refused a request."""


def _error_text(response) -> str:
    try:
        body = response.json()
    except ValueError:
        return response.text[:500]
    messages = [json.loads(m).get("message", "") for m in json.loads(body.get("_server_messages", "[]"))]
    return "; ".join(m for m in messages if m) or str(body.get("exception") or body)[:500]


class ERP:
    def __init__(self, base=BASE, user="Administrator", password="admin"):
        self.base = base
        self.session = requests.Session()
        self._request("POST", "/api/method/login", data={"usr": user, "pwd": password})

    def _request(self, method, path, **kwargs):
        response = self.session.request(method, self.base + path, timeout=300, **kwargs)
        if not response.ok:
            raise ERPError(f"HTTP {response.status_code}: {_error_text(response)}")
        return response.json()

    def get(self, doctype, name):
        return self._request("GET", f"/api/resource/{doctype}/{name}")["data"]

    def list(self, doctype, filters=None, fields=("name",)):
        params = {"fields": json.dumps(list(fields)), "limit_page_length": 0,
                  "order_by": "creation asc"}
        if filters:
            params["filters"] = json.dumps(filters)
        return self._request("GET", f"/api/resource/{doctype}", params=params)["data"]

    def exists(self, doctype, name):
        return bool(self.list(doctype, [["name", "=", name]]))

    def insert(self, doctype, doc, submit=False):
        if submit:
            doc = {**doc, "docstatus": 1}
        return self._request("POST", f"/api/resource/{doctype}", json=doc)["data"]

    def update(self, doctype, name, fields):
        return self._request("PUT", f"/api/resource/{doctype}/{name}", json=fields)["data"]

    def submit(self, doctype, name):
        return self.update(doctype, name, {"docstatus": 1})

    def call(self, method, **payload):
        return self._request("POST", f"/api/method/{method}", json=payload).get("message")

    def add_tag(self, doctype, name, tag):
        self.call("frappe.desk.doctype.tag.tag.add_tag", tag=tag, dt=doctype, dn=name)

    def tags(self, doctype, name):
        rows = self.call("frappe.client.get_list", doctype="Tag Link", parent="Tag",
                         filters={"document_type": doctype, "document_name": name},
                         fields=["tag"], limit_page_length=0)
        return sorted(row["tag"] for row in rows)
