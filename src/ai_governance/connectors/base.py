"""Fælles connector-kontrakt (se specs/001-ai-governance-intake/contracts/connectors.md)."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


class ConnectorError(RuntimeError):
    pass


class NotConfigured(ConnectorError):
    pass


class Connector:
    name = "base"

    def lookup(self, query: str) -> list[dict[str, Any]]:
        """Kandidater til forudfyldning (navn, ref og nøglefelter)."""
        return []

    def prefill(self, ref: str) -> dict[str, Any]:
        """Spørgsmåls-id -> værdi hentet fra kildesystemet."""
        return {}

    def upsert(self, payload: dict[str, Any], external_id: str | None) -> str:
        raise NotImplementedError


class RestClient:
    def __init__(self, base_url: str | None, token: str | None = None, auth: tuple[str, str] | None = None, timeout: int = 20):
        if not base_url:
            raise NotConfigured("Base-URL er ikke sat (se config/settings.yaml og miljøvariabler)")
        import requests  # dovent: findes ikke nødvendigvis i browser-demoen (Pyodide)

        self.base = base_url.rstrip("/")
        self.s = requests.Session()
        self.s.headers.update({"Accept": "application/json", "Content-Type": "application/json"})
        if token:
            self.s.headers["Authorization"] = f"Bearer {token}"
        elif auth:
            self.s.auth = auth
        self.timeout = timeout

    def request(self, method: str, path: str, **kw: Any) -> Any:
        url = path if path.startswith("http") else f"{self.base}{path}"
        resp = self.s.request(method, url, timeout=self.timeout, **kw)
        if resp.status_code >= 400:
            raise ConnectorError(f"{method} {path} → HTTP {resp.status_code}: {resp.text[:300]}")
        return resp.json() if resp.content else {}


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols: list[str] = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:  # utf-8-sig så Excel læser æøå korrekt
        w = csv.DictWriter(fh, fieldnames=cols, delimiter=";")
        w.writeheader()
        for r in rows:
            w.writerow({k: (", ".join(map(str, v)) if isinstance(v, list) else v) for k, v in r.items()})
