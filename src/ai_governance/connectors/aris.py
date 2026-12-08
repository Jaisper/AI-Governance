"""ARIS-connector (procesmodeller).

Standard er fil-eksport (JSON + CSV) til import via ARIS-script/report. REST-tilstand bruger
endpoints fra config/settings.yaml – verificér stier og metamodel mod jeres ARIS-version.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import quote

from .. import config
from .base import Connector, RestClient, write_csv, write_json


class ArisConnector(Connector):
    name = "aris"

    def __init__(self, cfg: dict[str, Any] | None = None, client: RestClient | None = None):
        self.cfg = cfg or config.section("aris")
        self.mode = self.cfg.get("mode", "file")
        self._client = client

    @property
    def client(self) -> RestClient:
        if self._client is None:
            self._client = RestClient(config.env(self.cfg, "base_url_env"), token=config.env(self.cfg, "token_env"))
        return self._client

    def lookup(self, query: str) -> list[dict[str, Any]]:
        if self.mode != "rest":
            return []
        res = self.client.request("GET", self.cfg["endpoints"]["process_search"].format(query=quote(query)))
        items = res if isinstance(res, list) else res.get("items", [])
        return [{"ref": i.get("guid") or i.get("id"), "name": i.get("name")} for i in items]

    def prefill(self, ref: str) -> dict[str, Any]:
        hits = self.lookup(ref)
        return {"aris_processes": ", ".join(h["ref"] for h in hits if h.get("ref"))} if hits else {}

    def export_files(self, payload: dict[str, Any], out_dir: Path) -> list[Path]:
        ref = payload["attributes"].get("AT_AI_GOVERNANCE_ID", "ukendt")
        p1 = out_dir / f"{ref}_aris_object.json"
        p2 = out_dir / f"{ref}_aris_process_links.csv"
        write_json(p1, payload)
        write_csv(p2, [{"governance_id": ref, "process": p, "object_type": payload["object_type"]} for p in payload["process_links"]])
        return [p1, p2]

    def upsert(self, payload: dict[str, Any], external_id: str | None) -> str:
        if self.mode != "rest":
            files = self.export_files(payload, Path(self.cfg.get("export_dir", "exports/aris")))
            return f"file:{files[0]}"
        body = {"database": self.cfg.get("database"), "typeName": payload["object_type"],
                "attributes": payload["attributes"], "processLinks": payload["process_links"]}
        path = self.cfg["endpoints"]["object_upsert"] + (f"/{external_id}" if external_id else "")
        res = self.client.request("PUT" if external_id else "POST", path, json=body)
        return external_id or str(res.get("guid") or res.get("id"))
