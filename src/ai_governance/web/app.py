"""Webbrugerflade og JSON-API (specs/002-web-ux/contracts/api.md).

Start: `aigov serve` (kræver `pip install 'ai-governance[web]'`).
Autentificering forventes håndteret af en SSO/reverse proxy, der sætter `X-Remote-User`.
Endpoint-logikken og rutetabellen (`_ROUTES`) ligger i `api.py` og deles med browser-demoen (specs/004-pages-demo).
Dette modul tilføjer kun det, der er særligt for HTTP: sikkerhedsmiddleware, brugeridentitet, JSON-parsing,
downloads og den statiske frontend (specs/019 FR-3).

Sikkerhed i HTTP-laget (specs/018): sikkerhedsheadere på alle svar, CSRF-værn på ændrende kald, valgfrit krav om
SSO-bruger (`AIGOV_REQUIRE_REMOTE_USER=1`) og lukket OpenAPI-dokumentation (åbnes med `AIGOV_API_DOCS=1`).
"""
from __future__ import annotations

import json
import logging
import os
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from .. import __version__, knowledge, oplog
from ..connectors.registry import get_connector
from ..store import Store
from .api import _ROUTES, ApiError, GovernanceApi, Route, call_route
from .assets import asset_version, versioned, versioned_modules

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


def problem_reason(status: int, message: str) -> str:
    """Kort årsagskode for en afvist forespørgsel i driftsloggen (specs/028)."""
    if status == 401:
        return "sso_missing"
    return "csrf" if "CSRF" in message else "origin"


def route_template(method: str, path: str) -> str:
    """Rutens skabelon (fx /api/systems/{system_id}) – driftsloggen gemmer aldrig den konkrete sti eller query."""
    for route in _ROUTES:
        if route.method == method.upper() and route.rx.match(path):
            return route.pattern
    return "(ukendt rute)"


def create_app(db_path: str | None = None, connector_factory=get_connector, agent_factory=None,
               guide_answerer=None) -> FastAPI:
    """Byg FastAPI-appen: sikkerhedsmiddleware, API-ruterne fra `_ROUTES` og den statiske frontend.

    Fabrikkerne (`connector_factory`, `agent_factory`, `guide_answerer`) kan udskiftes i tests.
    """
    docs = _flag("AIGOV_API_DOCS")   # OpenAPI er lukket som standard (specs/018 FR-5)
    app = FastAPI(title="AI Governance", docs_url="/api/docs" if docs else None, redoc_url=None,
                  openapi_url="/openapi.json" if docs else None)

    if not oplog.log.handlers:
        oplog.configure()

    @app.middleware("http")
    async def security(request: Request, call_next):
        """Afvis forespørgsler, der ikke må nå API'et (CSRF, manglende SSO-bruger), sæt sikkerhedsheadere på alle svar,
        og skriv API-kald i driftsloggen (specs/028) – uden bruger, indhold eller query."""
        start, rid = time.perf_counter(), uuid.uuid4().hex[:16]
        method, path = request.method, request.url.path
        is_api = path.startswith("/api/")
        fields = {"method": method, "route": route_template(method, path), "request_id": rid} if is_api else {}
        problem = request_problem(method, path, {k.lower(): v for k, v in request.headers.items()},
                                  request.headers.get("host"))
        if problem:
            response = JSONResponse({"detail": problem[1]}, status_code=problem[0])
            oplog.event("http.rejected", logging.WARNING, status=problem[0], reason=problem_reason(*problem), **fields)
        else:
            try:
                response = await call_next(request)
            except Exception as exc:
                if is_api:
                    oplog.event("http.error", logging.ERROR, error=type(exc).__name__,
                                duration_ms=round((time.perf_counter() - start) * 1000, 1), **fields)
                raise
            if is_api:
                oplog.event("http.request", oplog.level_for(response.status_code), status=response.status_code,
                            duration_ms=round((time.perf_counter() - start) * 1000, 1), **fields)
        for k, v in SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        if is_api:
            response.headers.setdefault("X-Request-ID", rid)
        return response

    api = GovernanceApi(Store(db_path), connector_factory=connector_factory, agent_factory=agent_factory,
                        guide_answerer=guide_answerer)
    # specs/012 FR-2: forældede vurderinger (passerede datoer, ny vidensbase) genberegnes ved opstart
    if os.environ.get("AIGOV_REASSESS_ON_START", "1") != "0":
        api.svc("system").reassess()
    oplog.event("app.started", version=__version__, rule_version=knowledge.rule_version())

    def actor(request: Request) -> str:
        # Identiteten sættes af SSO-proxyen; AIGOV_ACTOR bruges ved lokal kørsel uden proxy.
        return request.headers.get("X-Remote-User") or os.environ.get("AIGOV_ACTOR") or "web"

    def endpoint(route: Route):
        """Lav en FastAPI-handler for én rute i rutetabellen."""
        async def handle(request: Request) -> Response:
            raw = await request.body()
            try:
                body = json.loads(raw) if raw.strip() else {}
            except ValueError:
                raise HTTPException(422, "Forespørgslens indhold er ikke gyldig JSON")
            if not isinstance(body, dict):
                raise HTTPException(422, "Forespørgslens indhold skal være et JSON-objekt")
            try:
                # Endpoint-logikken er synkron (SQLite, kald til Claude) – kør den uden for event-loopet.
                out = await run_in_threadpool(call_route, route, api, body=body, actor=actor(request),
                                              query=dict(request.query_params), params=dict(request.path_params))
            except ApiError as exc:
                raise HTTPException(exc.status, exc.detail)
            if route.download:
                name, content = out
                return PlainTextResponse(content, media_type=route.download,
                                         headers={"Content-Disposition": f'attachment; filename="{name}"'})
            return JSONResponse(jsonable_encoder(out))
        return handle

    # Alle API-ruter kommer fra rutetabellen i api.py (specs/019 FR-3) – samme tabel som browser-demoen.
    for route in _ROUTES:
        app.add_api_route(route.pattern, endpoint(route), methods=[route.method], include_in_schema=docs)

    # ------------------------------------------------------------------ frontend
    version = asset_version(STATIC)
    modules = versioned_modules(STATIC, version)   # læses én gang; stien slås op i en ordbog, ikke i filsystemet

    @app.get("/static/{name:path}.js", include_in_schema=False)
    def module(name: str) -> Response:
        """Server ES-moduler med versionerede imports (cache-busting, se `assets.versioned_modules`)."""
        source = modules.get(f"{name}.js")
        if source is None:
            raise HTTPException(404, "Not Found")
        return Response(source, media_type="text/javascript; charset=utf-8")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    index_html = versioned((STATIC / "index.html").read_text(encoding="utf-8"), version)

    @app.get("/")
    def index() -> HTMLResponse:
        """Forsiden. Må ikke caches, så en ny version altid henter de nye, versionerede filer."""
        return HTMLResponse(index_html, headers={"Cache-Control": "no-cache"})

    return app
