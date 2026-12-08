"""Decision Focus (GRC)-connector.

Standard er fil-eksport (JSON + CSV), som kan indlæses i Decision Focus. REST-tilstand bruger
endpoints fra config/settings.yaml, som skal aftales med leverandøren.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import quote

from .. import config
from .base import Connector, RestClient, write_csv, write_json


class DecisionFocusConnector(Connector):
    name = "decision_focus"

    def __init__(self, cfg: dict[str, Any] | None = None, client: RestClient | None = None):
        self.cfg = cfg or config.section("decision_focus")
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
        path = self.cfg["endpoints"]["asset_search"].format(query=quote(query))
        res = self.client.request("GET", path)
        items = res if isinstance(res, list) else res.get("items", [])
        return [{"ref": i.get("id"), "name": i.get("name"), **{k: v for k, v in i.items() if k in ("processing_activity_id",)}} for i in items]

    def prefill(self, ref: str) -> dict[str, Any]:
        hits = [h for h in self.lookup(ref) if str(h.get("ref")) == ref]
        return {"ropa_reference": hits[0]["processing_activity_id"]} if hits and hits[0].get("processing_activity_id") else {}

    def export_files(self, payload: dict[str, Any], out_dir: Path) -> list[Path]:
        asset_ref = payload["asset"]["external_ref"]
        p1 = out_dir / f"{asset_ref}_asset.json"
        p2 = out_dir / f"{asset_ref}_requirement_assessments.csv"
        write_json(p1, payload["asset"])
        write_csv(p2, payload["requirement_assessments"])
        return [p1, p2]

    def upsert(self, payload: dict[str, Any], external_id: str | None) -> str:
        if self.mode != "rest":
            files = self.export_files(payload, Path(self.cfg.get("export_dir", "exports/decision_focus")))
            return f"file:{files[0]}"
        ep = self.cfg["endpoints"]
        res = self.client.request("PUT" if external_id else "POST",
                                  ep["asset_upsert"] + (f"/{external_id}" if external_id else ""), json=payload["asset"])
        asset_id = external_id or str(res.get("id"))
        for a in payload["requirement_assessments"]:
            self.client.request("POST", ep["assessment_upsert"], json={**a, "asset_id": asset_id})
        return asset_id
