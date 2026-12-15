"""Browser-demo (GitHub Pages): samme API og forretningslogik, men uden netværk (specs/004-pages-demo).

Køres i Pyodide af `static/demo.js`. Integrationer simuleres (intet sendes), og Claude-assistenten er slået fra.
Kan også bruges fra CPython (tests).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import yaml

from ..config import ROOT
from ..connectors.base import Connector, ConnectorError
from ..intake.agent import AgentUnavailable
from ..service import GovernanceService
from ..store import Store
from ..sync import sync
from .api import GovernanceApi, dispatch

ACTOR = "demo-bruger"
LABEL = {"servicenow": "ServiceNow", "decision_focus": "Decision Focus", "aris": "ARIS"}
EXAMPLES = ["tae-helbredsvurdering", "tae-sagsbehandling", "pensionsraadgiver-chat", "levetidsmodel"]


class DemoConnector(Connector):
    """Simuleret målsystem: opslag er ikke muligt, og upsert sender intet."""

    def __init__(self, name: str):
        self.name = name

    def lookup(self, query: str) -> list[dict[str, Any]]:
        raise ConnectorError(f"{LABEL.get(self.name, self.name)} er ikke forbundet i demoen")

    def prefill(self, ref: str) -> dict[str, Any]:
        raise ConnectorError(f"{LABEL.get(self.name, self.name)} er ikke forbundet i demoen")

    def upsert(self, payload: dict[str, Any], external_id: str | None) -> str:
        if external_id:
            return external_id
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[:8]
        return f"demo:{self.name}-{digest}"


def no_agent(service: GovernanceService, system_id: str) -> Any:
    """Assistenten findes ikke i demoen."""
    raise AgentUnavailable("Claude-assistenten kræver en serverinstallation med API-adgang og er slået fra i demoen")


def no_guide_ai(question: str) -> Any:
    """AI-svar i vejledningen findes ikke i demoen (søgningen virker)."""
    raise AgentUnavailable("AI-svar kræver en serverinstallation med API-adgang og er slået fra i demoen – søgeresultaterne nedenfor virker")


def seed(store: Store) -> None:
    """Referencescenarierne + et ufærdigt system, så alle trin i flowet kan ses."""
    svc = GovernanceService(store, actor="demo-seed")
    ids = {}
    for name in EXAMPLES:
        answers = yaml.safe_load((ROOT / "examples" / f"{name}.yaml").read_text(encoding="utf-8"))["answers"]
        s = svc.create()
        svc.record_answers(s.id, answers, source="import")
        ids[name] = s.id
    s = svc.create()
    svc.record_answers(s.id, {
        "system_name": "Fastholdelsesmodel", "description": "Forudsiger risiko for flytning af pensionsordning og foreslår kontakt.",
        "purpose": "Reducere flytninger gennem rettidig rådgivning.", "business_unit": "Kunde & Rådgivning",
        "system_owner": "crm.chef", "lifecycle_stage": "idea", "techniques": ["machine_learning"], "sourcing": "in_house",
        "markets_under_own_name": False, "uses_gpai": False, "hosting": "on_prem",
    }, source="import")
    # Lidt fremdrift, så vurdering og integration ikke er tomme
    for req, status, ref in [("PEN-SII-GOV", "implemented", "DF-CTRL-1042"), ("AIA-ART4", "implemented", "DF-CTRL-0007"),
                             ("GDPR-ART30", "implemented", "DF-CTRL-0311"), ("AIA-ART9", "in_progress", ""),
                             ("PEN-FAL3A-CHECK", "in_progress", "")]:
        svc.set_obligation_status(ids["tae-helbredsvurdering"], req, status, "Demo-data", ref)
    # Udløste dokumenter (specs/007-dokumenter): DPIA + FRIA-udkast og en art. 30-linje
    svc.create_dpia(ids["tae-helbredsvurdering"])
    svc.create_artefact(ids["tae-helbredsvurdering"], "fria")
    svc.create_artefact(ids["tae-sagsbehandling"], "ropa")
    for target in ("decision_focus", "aris"):
        sync(store, ids["levetidsmodel"], target, apply=True, actor="demo-seed", connector=DemoConnector(target))


class Demo:
    """Browser-demoens Python-side: samme `GovernanceApi` og rutetabel som serveren, med en database i IndexedDB."""
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._open()

    def _open(self) -> None:
        store = Store(self.db_path)
        if not store.list():
            seed(store)
        GovernanceService(store, actor="system").reassess()   # specs/012 FR-2: fx efter en passeret dato
        self.api = GovernanceApi(store, connector_factory=DemoConnector, agent_factory=no_agent, guide_answerer=no_guide_ai)

    def handle(self, method: str, url: str, body_json: str | None = None) -> str:
        """Kald en API-rute fra JavaScript (via Pyodide) og returnér svaret som JSON-tekst."""
        body = json.loads(body_json) if body_json else None
        status, data = dispatch(self.api, method, url, body, actor=ACTOR)
        return json.dumps({"status": status, "data": data, "text": isinstance(data, str)}, ensure_ascii=False, default=str)

    def reset(self) -> None:
        """Slet demoens data og start forfra."""
        self.api.store.conn.close()
        if Path(self.db_path).exists():
            os.remove(self.db_path)
        self._open()
