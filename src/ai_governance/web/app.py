"""Webbrugerflade og JSON-API (specs/002-web-ux/contracts/api.md).

Start: `aigov serve` (kræver `pip install 'ai-governance[web]'`).
Autentificering forventes håndteret af en SSO/reverse proxy, der sætter `X-Remote-User`.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .. import knowledge, views
from ..connectors.base import ConnectorError
from ..connectors.registry import get_connector
from ..intake.agent import AgentSession, AgentUnavailable
from ..mapping import TARGETS
from ..report import render
from ..service import GovernanceService
from ..store import Store
from ..sync import sync

STATIC = Path(__file__).parent / "static"
STATUSES = {"open", "in_progress", "implemented", "not_applicable"}
LOOKUP_SYSTEMS = {"servicenow", "aris", "decision_focus"}


def create_app(db_path: str | None = None, connector_factory=get_connector, agent_factory=AgentSession) -> FastAPI:
    app = FastAPI(title="AI Governance", docs_url="/api/docs", redoc_url=None)
    store = Store(db_path)
    sessions: dict[str, Any] = {}

    def svc(request: Request) -> GovernanceService:
        actor = request.headers.get("X-Remote-User") or os.environ.get("AIGOV_ACTOR") or "web"
        return GovernanceService(store, actor=actor)

    def load(system_id: str):
        try:
            return store.get(system_id)
        except KeyError:
            raise HTTPException(404, f"AI-system {system_id} findes ikke")

    # ------------------------------------------------------------------ meta & portefølje
    @app.get("/api/meta")
    def meta() -> dict[str, Any]:
        return views.meta()

    @app.get("/api/systems")
    def list_systems() -> dict[str, Any]:
        items = [views.summary(store, s) for s in store.list()]
        kpi = {
            "total": len(items),
            "high_or_prohibited": sum(1 for i in items if i["risk_class"] in ("high", "prohibited")),
            "prohibited": sum(1 for i in items if i["risk_class"] == "prohibited"),
            "dora_critical": sum(1 for i in items if i["dora_cif"]),
            "open_obligations": sum(i["obligations_total"] - i["obligations_done"] for i in items),
            "incomplete": sum(1 for i in items if i["next_step"] == "registrering"),
            "out_of_sync": sum(1 for i in items if any(v != "current" for v in i["sync"].values())),
        }
        return {"kpi": kpi, "items": items}

    @app.post("/api/systems")
    def create(request: Request) -> dict[str, Any]:
        s = svc(request).create()
        return views.state(store, s)

    @app.get("/api/systems/{system_id}")
    def get_system(system_id: str) -> dict[str, Any]:
        return views.state(store, load(system_id))

    # ------------------------------------------------------------------ registrering
    @app.patch("/api/systems/{system_id}/answers")
    def answers(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        load(system_id)
        system, errors = svc(request).record_answers(system_id, body.get("answers") or {}, source="user")
        return {**views.state(store, system), "errors": errors}

    @app.post("/api/systems/{system_id}/confirm")
    def confirm(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        load(system_id)
        return views.state(store, svc(request).confirm(system_id, list(body.get("question_ids") or [])))

    @app.get("/api/lookup/{system}")
    def lookup(system: str, q: str) -> dict[str, Any]:
        if system not in LOOKUP_SYSTEMS:
            raise HTTPException(400, "Ukendt system")
        try:
            return {"candidates": connector_factory(system).lookup(q)}
        except ConnectorError as exc:
            raise HTTPException(503, str(exc))

    @app.post("/api/systems/{system_id}/prefill")
    def prefill(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        load(system_id)
        source = body.get("system")
        if source not in LOOKUP_SYSTEMS:
            raise HTTPException(400, "Ukendt system")
        try:
            values = connector_factory(source).prefill(str(body.get("ref", "")))
        except ConnectorError as exc:
            raise HTTPException(503, str(exc))
        system, errors = svc(request).record_answers(system_id, values, source=source, confirmed=False)
        return {**views.state(store, system), "errors": errors, "prefilled": list(values)}

    @app.post("/api/systems/{system_id}/chat")
    def chat(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        load(system_id)
        try:
            session = sessions.get(system_id)
            if session is None:
                session = agent_factory(svc(request), system_id)
                sessions[system_id] = session
                replies = session.start() if not body.get("message") else session.send(str(body["message"]))
            else:
                replies = session.send(str(body.get("message", "")))
        except AgentUnavailable as exc:
            raise HTTPException(503, str(exc))
        return {"replies": replies, "state": views.state(store, store.get(system_id))}

    # ------------------------------------------------------------------ vurdering
    @app.patch("/api/systems/{system_id}/obligations/{requirement_id}")
    def obligation(system_id: str, requirement_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        load(system_id)
        status = body.get("status")
        if status not in STATUSES:
            raise HTTPException(400, f"Ugyldig status. Gyldige: {sorted(STATUSES)}")
        try:
            s = svc(request).set_obligation_status(system_id, requirement_id, status, body.get("note") or "")
        except KeyError as exc:
            raise HTTPException(404, str(exc))
        return views.state(store, s)

    @app.get("/api/requirements")
    def requirements() -> dict[str, Any]:
        systems = store.list()
        counts: dict[str, int] = {}
        for s in systems:
            for o in s.obligations:
                counts[o.requirement_id] = counts.get(o.requirement_id, 0) + 1
        return {"systems": len(systems), "items": [
            {**r.model_dump(exclude={"applies_when"}), "area": views.REGULATION_AREA.get(r.regulation, "sector"),
             "applies_to": counts.get(r.id, 0)} for r in knowledge.requirements()
        ]}

    # ------------------------------------------------------------------ integration
    @app.get("/api/systems/{system_id}/integration")
    def integration(system_id: str) -> dict[str, Any]:
        return views.integration(store, load(system_id))

    @app.post("/api/systems/{system_id}/sync/{target}")
    def do_sync(system_id: str, target: str, request: Request, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        load(system_id)
        if target not in TARGETS:
            raise HTTPException(400, "Ukendt målsystem")
        if not body.get("confirm"):
            raise HTTPException(400, "Synkronisering kræver bekræftelse")
        r = sync(store, system_id, target, apply=True, actor=svc(request).actor,
                 connector=None if connector_factory is get_connector else connector_factory(target))
        return {"action": r.action, "external_id": r.external_id, "message": r.message,
                "integration": views.integration(store, store.get(system_id))}

    # ------------------------------------------------------------------ dossier & revisionsspor
    @app.get("/api/systems/{system_id}/audit")
    def audit(system_id: str) -> dict[str, Any]:
        load(system_id)
        import json
        return {"events": [{"seq": e["seq"], "ts": e["ts"], "actor": e["actor"], "action": e["action"],
                            "payload": json.loads(e["payload"])} for e in store.events(system_id)]}

    @app.get("/api/systems/{system_id}/report.md")
    def report(system_id: str) -> PlainTextResponse:
        s = load(system_id)
        return PlainTextResponse(render(s), media_type="text/markdown; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="{s.id}-dossier.md"'})

    @app.get("/api/audit/verify")
    def verify() -> dict[str, Any]:
        ok, msg = store.verify_audit_chain()
        return {"ok": ok, "message": msg}

    # ------------------------------------------------------------------ frontend
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    return app
