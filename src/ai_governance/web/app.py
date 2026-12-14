"""Webbrugerflade og JSON-API (specs/002-web-ux/contracts/api.md).

Start: `aigov serve` (kræver `pip install 'ai-governance[web]'`).
Autentificering forventes håndteret af en SSO/reverse proxy, der sætter `X-Remote-User`.
Endpoint-logikken ligger i `api.py` og deles med browser-demoen (specs/004-pages-demo).

Sikkerhed i HTTP-laget (specs/018): sikkerhedsheadere på alle svar, CSRF-værn på ændrende kald, valgfrit krav om
SSO-bruger (`AIGOV_REQUIRE_REMOTE_USER=1`) og lukket OpenAPI-dokumentation (åbnes med `AIGOV_API_DOCS=1`).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from ..connectors.registry import get_connector
from ..store import Store
from .api import ApiError, GovernanceApi, check_size
from .assets import asset_version, versioned

STATIC = Path(__file__).parent / "static"

# Sikkerhedsheadere på alle svar (specs/018 FR-4). Webfladen bruger kun egne scripts og styles; inline style-
# attributter bruges i skabelonerne, derfor 'unsafe-inline' for styles (ikke for scripts).
SECURITY_HEADERS = {
    "Content-Security-Policy": ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                                "img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; "
                                "form-action 'self'; frame-ancestors 'none'"),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}
CSRF_HEADER = ("x-requested-with", "aigov")   # sættes af app.js på alle kald (specs/018 FR-3)
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _flag(name: str) -> bool:
    return os.environ.get(name, "0").strip().lower() in {"1", "true", "yes", "ja"}


def request_problem(method: str, path: str, headers: dict[str, str], host: str | None) -> tuple[int, str] | None:
    """Afvis en API-forespørgsel før endpoint-logikken? Returnerer (status, besked) eller None.

    - CSRF (FR-3): ændrende kald skal have `X-Requested-With: aigov`. En fremmed hjemmeside kan ikke sætte en
      brugerdefineret header uden CORS-tilladelse (preflight), og appen giver ingen. Sender browseren `Origin`,
      skal den pege på appens egen vært.
    - SSO (FR-6): med `AIGOV_REQUIRE_REMOTE_USER=1` kræves `X-Remote-User` på alle API-kald.
    `headers` har nøgler med små bogstaver.
    """
    if not path.startswith("/api/"):
        return None
    if _flag("AIGOV_REQUIRE_REMOTE_USER") and not headers.get("x-remote-user", "").strip():
        return 401, "Ingen bruger fra SSO (X-Remote-User mangler)"
    if method.upper() in UNSAFE_METHODS:
        if headers.get(CSRF_HEADER[0], "").lower() != CSRF_HEADER[1]:
            return 403, "Forespørgslen mangler headeren X-Requested-With: aigov (CSRF-værn)"
        origin = headers.get("origin")
        if origin and host and urlsplit(origin).netloc.lower() != host.lower():
            return 403, "Forespørgslen kommer fra en anden hjemmeside (Origin passer ikke)"
    return None


def create_app(db_path: str | None = None, connector_factory=get_connector, agent_factory=None,
               guide_answerer=None) -> FastAPI:
    docs = _flag("AIGOV_API_DOCS")   # OpenAPI er lukket som standard (specs/018 FR-5)
    app = FastAPI(title="AI Governance", docs_url="/api/docs" if docs else None, redoc_url=None,
                  openapi_url="/openapi.json" if docs else None)

    @app.middleware("http")
    async def security(request: Request, call_next):
        problem = request_problem(request.method, request.url.path, {k.lower(): v for k, v in request.headers.items()},
                                  request.headers.get("host"))
        response = JSONResponse({"detail": problem[1]}, status_code=problem[0]) if problem else await call_next(request)
        for k, v in SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        return response

    api = GovernanceApi(Store(db_path), connector_factory=connector_factory, agent_factory=agent_factory,
                        guide_answerer=guide_answerer)
    # specs/012 FR-2: forældede vurderinger (passerede datoer, ny vidensbase) genberegnes ved opstart
    if os.environ.get("AIGOV_REASSESS_ON_START", "1") != "0":
        api.svc("system").reassess()

    def actor(request: Request) -> str:
        return request.headers.get("X-Remote-User") or os.environ.get("AIGOV_ACTOR") or "web"

    def call(fn, *args):
        try:
            for a in args:
                check_size(a)
            return fn(*args)
        except ApiError as exc:
            raise HTTPException(exc.status, exc.detail)

    # ------------------------------------------------------------------ meta & portefølje
    @app.get("/api/meta")
    def meta() -> dict[str, Any]:
        return api.meta()

    @app.get("/api/systems")
    def list_systems() -> dict[str, Any]:
        return api.list_systems()

    @app.post("/api/systems")
    def create(request: Request) -> dict[str, Any]:
        return api.create(actor(request))

    @app.post("/api/reassess")
    def reassess(request: Request, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        return call(api.reassess, body or {}, actor(request))

    # ------------------------------------------------------------------ fasttrack (specs/010-fasttrack)
    @app.get("/api/fasttrack")
    def fasttrack_profiles() -> dict[str, Any]:
        return api.fasttrack_profiles()

    @app.post("/api/fasttrack/{profile_id}")
    def start_fasttrack(profile_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.start_fasttrack, profile_id, body, actor(request))

    @app.post("/api/systems/{system_id}/fasttrack/recheck")
    def recheck_fasttrack(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.recheck_fasttrack, system_id, body, actor(request))

    @app.get("/api/systems/{system_id}")
    def get_system(system_id: str) -> dict[str, Any]:
        return call(api.get_system, system_id)

    # ------------------------------------------------------------------ registrering
    @app.patch("/api/systems/{system_id}/answers")
    def answers(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.answers, system_id, body, actor(request))

    @app.post("/api/systems/{system_id}/confirm")
    def confirm(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.confirm, system_id, body, actor(request))

    @app.get("/api/lookup/{system}")
    def lookup(system: str, q: str) -> dict[str, Any]:
        return call(api.lookup, system, q)

    @app.post("/api/systems/{system_id}/prefill")
    def prefill(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.prefill, system_id, body, actor(request))

    @app.post("/api/systems/{system_id}/chat")
    def chat(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.chat, system_id, body, actor(request))

    # ------------------------------------------------------------------ vurdering
    @app.patch("/api/systems/{system_id}/obligations/{requirement_id}")
    def obligation(system_id: str, requirement_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.obligation, system_id, requirement_id, body, actor(request))

    @app.post("/api/systems/{system_id}/decisions/{kind}")
    def decision(system_id: str, kind: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.decision, system_id, kind, body, actor(request))

    @app.get("/api/requirements")
    def requirements() -> dict[str, Any]:
        return api.requirements()

    # ------------------------------------------------------------------ integration
    @app.get("/api/systems/{system_id}/incident-duties")
    def incident_duties(system_id: str) -> dict[str, Any]:
        return call(api.incident_duties, system_id)

    @app.get("/api/systems/{system_id}/integration")
    def integration(system_id: str) -> dict[str, Any]:
        return call(api.integration, system_id)

    @app.post("/api/systems/{system_id}/sync/{target}")
    def do_sync(system_id: str, target: str, request: Request, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        return call(api.do_sync, system_id, target, body, actor(request))

    # ------------------------------------------------------------------ arkivering
    @app.post("/api/systems/{system_id}/archive")
    def archive(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.archive, system_id, body, actor(request))

    @app.post("/api/systems/{system_id}/restore")
    def restore(system_id: str, request: Request, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        return call(api.restore, system_id, body, actor(request))

    # ------------------------------------------------------------------ DPIA
    @app.get("/api/systems/{system_id}/dpia")
    def get_dpia(system_id: str) -> dict[str, Any]:
        return call(api.get_dpia, system_id)

    @app.post("/api/systems/{system_id}/dpia")
    def create_dpia(system_id: str, request: Request) -> dict[str, Any]:
        return call(api.create_dpia, system_id, actor(request))

    @app.patch("/api/systems/{system_id}/dpia")
    def update_dpia(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.update_dpia, system_id, body, actor(request))

    @app.post("/api/systems/{system_id}/dpia/status")
    def dpia_status(system_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.dpia_status, system_id, body, actor(request))

    @app.get("/api/systems/{system_id}/dpia.md")
    def dpia_md(system_id: str) -> PlainTextResponse:
        did, md = call(api.dpia_markdown, system_id)
        return PlainTextResponse(md, media_type="text/markdown; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="{did}.md"'})

    # ------------------------------------------------------------------ dokumenter (specs/007-dokumenter)
    @app.get("/api/systems/{system_id}/documents")
    def documents(system_id: str) -> dict[str, Any]:
        return call(api.documents, system_id)

    @app.get("/api/systems/{system_id}/documents/{type_id}")
    def get_document(system_id: str, type_id: str) -> dict[str, Any]:
        return call(api.get_document, system_id, type_id)

    @app.post("/api/systems/{system_id}/documents/{type_id}")
    def create_document(system_id: str, type_id: str, request: Request) -> dict[str, Any]:
        return call(api.create_document, system_id, type_id, actor(request))

    @app.patch("/api/systems/{system_id}/documents/{type_id}")
    def update_document(system_id: str, type_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.update_document, system_id, type_id, body, actor(request))

    @app.post("/api/systems/{system_id}/documents/{type_id}/status")
    def document_status(system_id: str, type_id: str, request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.document_status, system_id, type_id, body, actor(request))

    @app.get("/api/systems/{system_id}/documents/{type_id}/export.md")
    def document_md(system_id: str, type_id: str) -> PlainTextResponse:
        name, md = call(api.document_export, system_id, type_id, "md")
        return PlainTextResponse(md, media_type="text/markdown; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="{name}"'})

    @app.get("/api/systems/{system_id}/documents/{type_id}/export.csv")
    def document_csv(system_id: str, type_id: str) -> PlainTextResponse:
        name, data = call(api.document_export, system_id, type_id, "csv")
        return PlainTextResponse(data, media_type="text/csv; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="{name}"'})

    @app.get("/api/documents/{type_id}/export.csv")
    def export_register(type_id: str) -> PlainTextResponse:
        name, data = call(api.export_register, type_id)
        return PlainTextResponse(data, media_type="text/csv; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="{name}"'})

    # ------------------------------------------------------------------ dossier & revisionsspor
    @app.get("/api/systems/{system_id}/audit")
    def audit(system_id: str) -> dict[str, Any]:
        return call(api.audit, system_id)

    @app.get("/api/systems/{system_id}/report.md")
    def report(system_id: str) -> PlainTextResponse:
        sid, md = call(api.report, system_id)
        return PlainTextResponse(md, media_type="text/markdown; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="{sid}-dossier.md"'})

    # ------------------------------------------------------------------ brugervejledning
    @app.get("/api/guide")
    def guide() -> dict[str, Any]:
        return api.guide()

    @app.post("/api/guide/ask")
    def guide_ask(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.guide_ask, body)

    # ------------------------------------------------------------------ teknisk dokumentation (specs/017)
    @app.get("/api/tech-docs")
    def tech_docs() -> dict[str, Any]:
        return api.tech_docs()

    @app.post("/api/tech-docs/search")
    def tech_search(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        return call(api.tech_search, body)

    @app.get("/api/audit/verify")
    def verify(anchor: str | None = None) -> dict[str, Any]:
        return call(api.verify, {"anchor": anchor} if anchor else {})

    # ------------------------------------------------------------------ frontend
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    index_html = versioned((STATIC / "index.html").read_text(encoding="utf-8"), asset_version(STATIC))

    @app.get("/")
    def index() -> HTMLResponse:
        return HTMLResponse(index_html, headers={"Cache-Control": "no-cache"})

    return app
