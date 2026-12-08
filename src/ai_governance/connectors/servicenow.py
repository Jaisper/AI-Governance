"""ServiceNow Table API-connector (CMDB)."""
from __future__ import annotations

from typing import Any
from urllib.parse import quote

from .. import config
from .base import Connector, NotConfigured, RestClient

# ServiceNow-felt -> spørgsmåls-id (bruges til forudfyldning)
PREFILL_MAP = {
    "sys_id": "servicenow_ci",
    "name": "system_name",
    "short_description": "description",
    "owned_by": "system_owner",
    "business_unit": "business_unit",
    "vendor": "vendor",
    "u_dora_cif": "supports_critical_function",
}


class ServiceNowConnector(Connector):
    name = "servicenow"

    def __init__(self, cfg: dict[str, Any] | None = None, client: RestClient | None = None):
        self.cfg = cfg or config.section("servicenow")
        self._client = client
        self.table = self.cfg.get("ci_table", "cmdb_ci_business_app")

    @property
    def client(self) -> RestClient:
        if self._client is None:
            base = config.env(self.cfg, "base_url_env")
            if not base:
                raise NotConfigured("ServiceNow er ikke konfigureret (SERVICENOW_BASE_URL)")
            token = config.env(self.cfg, "token_env")
            user, pw = config.env(self.cfg, "user_env"), config.env(self.cfg, "password_env")
            self._client = RestClient(base, token=token, auth=(user, pw) if user and pw else None,
                                      timeout=int(self.cfg.get("timeout_seconds", 20)))
        return self._client

    def lookup(self, query: str) -> list[dict[str, Any]]:
        q = quote(f"nameLIKE{query}^ORsys_id={query}")
        fields = ",".join(PREFILL_MAP)
        res = self.client.request(
            "GET", f"/api/now/table/{self.table}?sysparm_query={q}&sysparm_limit=10&sysparm_display_value=true&sysparm_fields={fields}"
        )
        return [{"ref": r.get("sys_id"), "name": r.get("name"), "owner": r.get("owned_by"), "description": r.get("short_description")}
                for r in res.get("result", [])]

    def prefill(self, ref: str) -> dict[str, Any]:
        res = self.client.request("GET", f"/api/now/table/{self.table}/{ref}?sysparm_display_value=true")
        rec = res.get("result", {})
        out: dict[str, Any] = {}
        for sn_field, qid in PREFILL_MAP.items():
            v = rec.get(sn_field)
            if isinstance(v, dict):  # reference-felter med display_value
                v = v.get("display_value")
            if v not in (None, ""):
                out[qid] = v
        if out.get("supports_critical_function") not in (None, "yes", "no", "unknown"):
            out["supports_critical_function"] = {"true": "yes", "false": "no"}.get(str(out["supports_critical_function"]).lower(), "unknown")
        # forretningsservice via relation
        rel = self.client.request(
            "GET", f"/api/now/table/cmdb_rel_ci?sysparm_query={quote('child=' + ref)}&sysparm_display_value=true&sysparm_limit=1"
        )
        rels = rel.get("result", [])
        if rels:
            parent = rels[0].get("parent")
            out["business_service"] = parent.get("display_value") if isinstance(parent, dict) else parent
        return out

    def upsert(self, payload: dict[str, Any], external_id: str | None) -> str:
        table = payload.get("table", self.table)
        record = payload["record"]
        if external_id:
            self.client.request("PATCH", f"/api/now/table/{table}/{external_id}", json=record)
            sys_id = external_id
        else:
            res = self.client.request("POST", f"/api/now/table/{table}", json=record)
            sys_id = res["result"]["sys_id"]
        for rel in payload.get("relations", []):
            self._ensure_relation(sys_id, rel)
        return sys_id

    def _ensure_relation(self, ci_sys_id: str, rel: dict[str, Any]) -> None:
        svc_table = self.cfg.get("service_table", "cmdb_ci_service")
        svc = self.client.request("GET", f"/api/now/table/{svc_table}?sysparm_query={quote('name=' + str(rel['to']))}&sysparm_limit=1")
        services = svc.get("result", [])
        if not services:
            return  # forretningsservice findes ikke – registreres som åbent punkt af sync
        svc_id = services[0]["sys_id"]
        rtype = self.client.request("GET", f"/api/now/table/cmdb_rel_type?sysparm_query={quote('name=' + rel['type'])}&sysparm_limit=1")
        types = rtype.get("result", [])
        if not types:
            return
        q = quote(f"parent={svc_id}^child={ci_sys_id}^type={types[0]['sys_id']}")
        existing = self.client.request("GET", f"/api/now/table/cmdb_rel_ci?sysparm_query={q}&sysparm_limit=1")
        if not existing.get("result"):
            self.client.request("POST", "/api/now/table/cmdb_rel_ci", json={"parent": svc_id, "child": ci_sys_id, "type": types[0]["sys_id"]})
