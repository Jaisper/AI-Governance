"""Transportuafhængig API (specs/002-web-ux/contracts/api.md, specs/004-pages-demo).

Al endpoint-logik ligger her og bruges af både FastAPI-appen (`app.py`) og browser-demoen (`demo.py`),
så der kun findes én implementering. Kræver ikke FastAPI.

Konvention for review: hver offentlig metode på `GovernanceApi` er én rute i `_ROUTES` nederst. Metoderne
validerer input, kalder `GovernanceService` (der står for ændringer og revisionsspor) og returnerer
`views.state(...)`, så webfladen altid får hele det opdaterede billede. Fejl kastes som `ApiError(status, besked)`;
beskeden vises for brugeren. Brugeren (`actor`) kommer fra HTTP-laget.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any, Callable, NamedTuple
from urllib.parse import parse_qs, unquote, urlsplit

from .. import artefacts as art_mod
from .. import dpia as dpia_mod
from .. import fasttrack as ft_mod
from .. import guide, incidents, knowledge, views
from .. import implementation as impl_mod
from ..connectors.base import ConnectorError
from ..connectors.registry import get_connector
from ..mapping import TARGETS
from ..report import render
from ..service import GovernanceService
from ..store import Store
from ..sync import sync

STATUSES = {"open", "in_progress", "implemented", "not_applicable"}
LOOKUP_SYSTEMS = {"servicenow", "aris", "decision_focus"}


class ApiError(Exception):
    """En fejl, der vises for brugeren med HTTP-status (400 ugyldigt input, 404 findes ikke, 409 konflikt, 413 for stort,
    503 ekstern tjeneste utilgængelig).
    """
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


MAX_FIELD = 10_000  # tegn pr. tekstfelt (specs/014 FR-8)
MAX_ITEMS = 500
SESSION_IDLE_SECONDS = 30 * 60  # assistentsamtaler udløber efter 30 minutters inaktivitet (specs/018 FR-1)
MAX_SESSIONS = 200              # loft over samtidige samtaler i hukommelsen; den ældste fjernes først


def check_size(value: Any, path: str = "") -> None:
    """Afvis urimeligt store felter, før de når audit-loggen."""
    if isinstance(value, str):
        if len(value) > MAX_FIELD:
            raise ApiError(413, f"Feltet {path or 'tekst'} er for langt ({len(value)} tegn; højst {MAX_FIELD})")
    elif isinstance(value, dict):
        if len(value) > MAX_ITEMS:
            raise ApiError(413, f"For mange felter i {path or 'forespørgslen'} (højst {MAX_ITEMS})")
        for k, v in value.items():
            check_size(str(k), path)
            check_size(v, f"{path}.{k}" if path else str(k))
    elif isinstance(value, list):
        if len(value) > MAX_ITEMS:
            raise ApiError(413, f"For mange elementer i {path or 'forespørgslen'} (højst {MAX_ITEMS})")
        for i, v in enumerate(value):
            check_size(v, f"{path}[{i}]")


def _default_agent_factory(service: GovernanceService, system_id: str) -> Any:
    from ..intake.agent import AgentSession
    return AgentSession(service, system_id)


def _str_dict(value: Any) -> dict[str, str]:
    """Et objekt med tekstværdier fra en request-body – alt andet ignoreres."""
    if not isinstance(value, dict):
        return {}
    return {str(k): str(v) for k, v in value.items() if isinstance(v, (str, int, float))}


class GovernanceApi:
    """Endpoint-logikken. Én instans pr. server (eller demo); holder databasen og assistentsessionerne."""
    def __init__(self, store: Store, connector_factory: Callable[[str], Any] = get_connector,
                 agent_factory: Callable[..., Any] | None = None,
                 guide_answerer: Callable[[str], dict[str, Any]] | None = None):
        self.store = store
        self.connector_factory = connector_factory
        self.agent_factory = agent_factory or _default_agent_factory
        self.guide_answerer = guide_answerer or guide.default_answerer()
        # Assistentsamtaler pr. (system, bruger) -> (sidst brugt, session). En samtale deles aldrig mellem brugere,
        # og værktøjskald logges med den bruger, der har samtalen (specs/018 FR-1).
        self.sessions: dict[tuple[str, str], tuple[float, Any]] = {}
        self.clock: Callable[[], float] = time.monotonic

    # ------------------------------------------------------------------ hjælpere
    def svc(self, actor: str) -> GovernanceService:
        return GovernanceService(self.store, actor=actor)

    def load(self, system_id: str):
        try:
            return self.store.get(system_id)
        except KeyError:
            raise ApiError(404, f"AI-system {system_id} findes ikke")

    def writable(self, system_id: str):
        s = self.load(system_id)
        if s.archived:
            raise ApiError(409, "Systemet er arkiveret – gendan det for at foretage ændringer")
        return s

    # ------------------------------------------------------------------ meta & portefølje
    def log_export(self, route: Route, actor: str, params: dict[str, str], query: dict[str, Any], filename: str) -> None:
        """Udtræk af data (download af dossier, DPIA, dokumenter og CSV) logges i revisionssporet (specs/028)."""
        payload: dict[str, Any] = {"route": route.pattern, "file": filename,
                                   "format": "csv" if "csv" in (route.download or "") else "markdown"}
        if params.get("type_id"):
            payload["document_type"] = params["type_id"]
        if "aabne" in query:
            payload["only_open"] = str(query["aabne"]) in ("1", "['1']")
        self.store.log(params.get("system_id"), actor, "data.exported", payload)

    def meta(self) -> dict[str, Any]:
        return views.meta()

    def list_systems(self) -> dict[str, Any]:
        all_items = [views.summary(self.store, s) for s in self.store.list()]
        items = [i for i in all_items if not i["archived"]]
        archived = [i for i in all_items if i["archived"]]
        kpi = {
            "total": len(items),
            "high_or_prohibited": sum(1 for i in items if i["risk_class"] in ("high", "prohibited")),
            "prohibited": sum(1 for i in items if i["risk_class"] == "prohibited"),
            "dora_critical": sum(1 for i in items if i["dora_cif"]),
            "open_obligations": sum(i["obligations_total"] - i["obligations_done"] for i in items),
            "incomplete": sum(1 for i in items if i["next_step"] == "registrering"),
            "stale": sum(1 for i in items if i["stale"]),
            "out_of_sync": sum(1 for i in items if any(v != "current" for v in i["sync"].values())),
            "archived": len(archived),
        }
        return {"kpi": kpi, "items": items, "archived": archived}

    def create(self, actor: str) -> dict[str, Any]:
        return views.state(self.store, self.svc(actor).create())

    def incident_duties(self, system_id: str) -> dict[str, Any]:
        """Pligter ved en hændelse: AI Act, DORA og GDPR art. 33-34 (specs/014 FR-6)."""
        return incidents.overview(self.load(system_id).classification) or {"rule": None, "tracks": []}

    def get_system(self, system_id: str) -> dict[str, Any]:
        return views.state(self.store, self.load(system_id))

    def reassess(self, body: dict[str, Any], actor: str) -> dict[str, Any]:
        """Genberegn forældede vurderinger (specs/012 FR-2) – alle eller dem i `system_ids`."""
        ids = body.get("system_ids")
        return {"reassessed": self.svc(actor).reassess(list(ids) if ids else None)}

    # ------------------------------------------------------------------ fasttrack (specs/010-fasttrack)
    def fasttrack_profiles(self) -> dict[str, Any]:
        return {"profiles": ft_mod.public_profiles()}

    def start_fasttrack(self, profile_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        try:
            system = self.svc(actor).start_fasttrack(profile_id, body.get("answers") or {}, body.get("checks") or {})
        except ft_mod.FastTrackError as exc:
            raise ApiError(400, str(exc))
        return views.state(self.store, system)

    def recheck_fasttrack(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        try:
            system = self.svc(actor).recheck_fasttrack(system_id, body.get("checks") or {})
        except ft_mod.FastTrackError as exc:
            raise ApiError(400, str(exc))
        return views.state(self.store, system)

    # ------------------------------------------------------------------ registrering
    def answers(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        system, errors = self.svc(actor).record_answers(system_id, body.get("answers") or {}, source="user")
        return {**views.state(self.store, system), "errors": errors}

    def confirm(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        return views.state(self.store, self.svc(actor).confirm(system_id, list(body.get("question_ids") or [])))

    def lookup(self, system: str, q: str) -> dict[str, Any]:
        if system not in LOOKUP_SYSTEMS:
            raise ApiError(400, "Ukendt system")
        try:
            return {"candidates": self.connector_factory(system).lookup(q)}
        except ConnectorError as exc:
            raise ApiError(503, str(exc))

    def prefill(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        source = body.get("system")
        if source not in LOOKUP_SYSTEMS:
            raise ApiError(400, "Ukendt system")
        try:
            values = self.connector_factory(source).prefill(str(body.get("ref", "")))
        except ConnectorError as exc:
            raise ApiError(503, str(exc))
        system, errors = self.svc(actor).record_answers(system_id, values, source=source, confirmed=False)
        return {**views.state(self.store, system), "errors": errors, "prefilled": list(values)}

    def chat(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        from ..intake.agent import AgentUnavailable
        self.writable(system_id)
        key = (system_id, actor)
        try:
            session = self._session(key)
            if session is None:
                session = self.agent_factory(self.svc(actor), system_id)
                replies = session.start() if not body.get("message") else session.send(str(body["message"]))
            else:
                replies = session.send(str(body.get("message", "")))
        except AgentUnavailable as exc:
            raise ApiError(503, str(exc))
        self._keep_session(key, session)
        return {"replies": replies, "state": views.state(self.store, self.store.get(system_id))}

    def _session(self, key: tuple[str, str]) -> Any:
        """Brugerens igangværende samtale om systemet – eller None, hvis den ikke findes eller er udløbet."""
        now = self.clock()
        for k, (used, _) in list(self.sessions.items()):
            if now - used > SESSION_IDLE_SECONDS:
                del self.sessions[k]
        hit = self.sessions.get(key)
        return hit[1] if hit else None

    def _keep_session(self, key: tuple[str, str], session: Any) -> None:
        self.sessions[key] = (self.clock(), session)
        while len(self.sessions) > MAX_SESSIONS:
            oldest = min(self.sessions, key=lambda k: self.sessions[k][0])
            del self.sessions[oldest]

    # ------------------------------------------------------------------ vurdering
    def obligation(self, system_id: str, requirement_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        status = body.get("status")
        if status not in STATUSES:
            raise ApiError(400, f"Ugyldig status. Gyldige: {sorted(STATUSES)}")
        try:
            s = self.svc(actor).set_obligation_status(system_id, requirement_id, status, str(body.get("note") or ""),
                                                      str(body.get("evidence_ref") or ""))
        except KeyError as exc:
            raise ApiError(404, str(exc))
        except ValueError as exc:   # specs/024: henvisning eller begrundelse mangler
            raise ApiError(400, str(exc))
        return views.state(self.store, s)

    def decision(self, system_id: str, kind: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        """Styret menneskelig beslutning (specs/011 FR-2/FR-4): art. 6(3)-undtagelsen eller DPIA-screeningen."""
        self.writable(system_id)
        try:
            s = self.svc(actor).record_decision(system_id, kind, str(body.get("outcome") or ""),
                                                str(body.get("rationale") or ""), str(body.get("reference") or ""),
                                                str(body.get("dpo_advice") or ""), str(body.get("dpo_name") or ""),
                                                criteria_rationale=_str_dict(body.get("criteria_rationale")))
        except ValueError as exc:
            raise ApiError(400, str(exc))
        return views.state(self.store, s)

    def requirements(self) -> dict[str, Any]:
        systems = [s for s in self.store.list() if not s.archived]
        counts: dict[str, int] = {}
        for s in systems:
            for o in s.obligations:
                counts[o.requirement_id] = counts.get(o.requirement_id, 0) + 1
        return {"systems": len(systems), "items": [
            {**r.model_dump(exclude={"applies_when"}), "area": views.REGULATION_AREA.get(r.regulation, "sector"),
             "applies_to": counts.get(r.id, 0), "sources": knowledge.requirement_sources(r)} for r in knowledge.requirements()
        ]}

    # ------------------------------------------------------------------ integration
    def integration(self, system_id: str) -> dict[str, Any]:
        return views.integration(self.store, self.load(system_id))

    def do_sync(self, system_id: str, target: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        if target not in TARGETS:
            raise ApiError(400, "Ukendt målsystem")
        if not body.get("confirm"):
            raise ApiError(400, "Synkronisering kræver bekræftelse")
        r = sync(self.store, system_id, target, apply=True, actor=actor,
                 connector=None if self.connector_factory is get_connector else self.connector_factory(target))
        return {"action": r.action, "external_id": r.external_id, "message": r.message,
                "integration": views.integration(self.store, self.store.get(system_id))}

    # ------------------------------------------------------------------ arkivering (specs/005-arkivering)
    def archive(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        if not body.get("confirm"):
            raise ApiError(400, "Arkivering kræver bekræftelse")
        try:
            s = self.svc(actor).archive(system_id, str(body.get("reason") or ""))
        except ValueError as exc:
            raise ApiError(400, str(exc))
        return views.state(self.store, s)

    def restore(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.load(system_id)
        try:
            s = self.svc(actor).restore(system_id, str(body.get("note") or ""))
        except ValueError as exc:
            raise ApiError(409, str(exc))
        return views.state(self.store, s)

    # ------------------------------------------------------------------ DPIA (specs/006-dpia)
    def get_dpia(self, system_id: str) -> dict[str, Any]:
        s = self.load(system_id)
        d = s.dpia
        sc = dpia_mod.screening_for(s)
        return {
            "screening": sc,
            "screening_changed": bool(d and set(d.screening_at_creation) != set(sc["met"])),
            "dpia": d.model_dump() if d else None,
            "template": knowledge.dpia_template()["sections"],
            "high_threshold": knowledge.dpia_risks()["high_threshold"],
            "prior_consultation_required": dpia_mod.requires_prior_consultation(d) if d else False,
            "score_warnings": dpia_mod.score_warnings(d) if d else [],
            "next": {t: dpia_mod.problems_for(d, t) for t in dpia_mod.TRANSITIONS[d.status]} if d else {},
            "missing_risks": [r.model_dump() for r in dpia_mod.missing_catalogue_risks(s)] if d else [],
            "fria_required": "AIA-ART27" in {o.requirement_id for o in s.obligations},
            "archived": bool(s.archived),
        }

    def _dpia_call(self, fn, *args) -> dict[str, Any]:
        try:
            fn(*args)
        except KeyError as exc:
            raise ApiError(404, str(exc).strip("'\""))
        except ValueError as exc:
            raise ApiError(400, str(exc))
        return self.get_dpia(args[0])

    def create_dpia(self, system_id: str, actor: str) -> dict[str, Any]:
        self.writable(system_id)
        return self._dpia_call(self.svc(actor).create_dpia, system_id)

    def update_dpia(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        return self._dpia_call(self.svc(actor).update_dpia, system_id, body)

    def dpia_status(self, system_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        self.writable(system_id)
        return self._dpia_call(self.svc(actor).set_dpia_status, system_id, str(body.get("status") or ""), str(body.get("note") or ""))

    def dpia_markdown(self, system_id: str) -> tuple[str, str]:
        s = self.load(system_id)
        if not s.dpia:
            raise ApiError(404, "Der er ikke oprettet en DPIA")
        return s.dpia.id, dpia_mod.render(s)

    # ------------------------------------------------------------------ dokumenter (specs/007-dokumenter)
    def documents(self, system_id: str) -> dict[str, Any]:
        s = self.load(system_id)
        return {"documents": art_mod.overview(s), "archived": bool(s.archived)}

    def get_document(self, system_id: str, type_id: str) -> dict[str, Any]:
        s = self.load(system_id)
        try:
            t = art_mod.get_type(type_id)
        except KeyError as exc:
            raise ApiError(404, str(exc).strip("'\""))
        ctx = art_mod.context(s)
        a = s.artefacts.get(type_id)
        sections = [{**{k: v for k, v in sec.items() if k not in ("value", "when")},
                     "suggestion": art_mod.suggest(sec, s, ctx)} for sec in art_mod.visible_sections(t, s, ctx)]
        out = {
            "type": {k: t.get(k) for k in ("id", "title", "short", "reference", "description", "trigger_text", "satisfies", "format",
                                           "outcome")},
            "review_role": (t.get("workflow") or {}).get("review"),
            "statuses": art_mod.status_labels(t),
            "steps": ["draft", "review", "approved"] if (t.get("workflow") or {}).get("review") else ["draft", "approved"],
            "triggered": art_mod.is_triggered(t, s, ctx),
            "sections": sections,
            "artefact": a.model_dump() if a else None,
            "next": {x: art_mod.problems_for(s, a, x) for x in art_mod.transitions(t)[a.status]} if a else {},
            "archived": bool(s.archived),
        }
        if a and t.get("format") == "register":
            header, values = art_mod.row(s, type_id)
            out["row"] = {"header": header, "values": values, "tsv": art_mod.to_tsv(values),
                          "tsv_with_header": art_mod.to_tsv(header) + "\n" + art_mod.to_tsv(values)}
        return out

    def _doc_call(self, fn, system_id: str, type_id: str, *args) -> dict[str, Any]:
        self.writable(system_id)
        try:
            fn(system_id, type_id, *args)
        except KeyError as exc:
            raise ApiError(404, str(exc).strip("'\""))
        except ValueError as exc:
            raise ApiError(400, str(exc))
        return self.get_document(system_id, type_id)

    def create_document(self, system_id: str, type_id: str, actor: str) -> dict[str, Any]:
        return self._doc_call(self.svc(actor).create_artefact, system_id, type_id)

    def update_document(self, system_id: str, type_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        return self._doc_call(self.svc(actor).update_artefact, system_id, type_id, body)

    def document_status(self, system_id: str, type_id: str, body: dict[str, Any], actor: str) -> dict[str, Any]:
        return self._doc_call(self.svc(actor).set_artefact_status, system_id, type_id,
                              str(body.get("status") or ""), str(body.get("note") or ""))

    def document_export(self, system_id: str, type_id: str, fmt: str) -> tuple[str, str]:
        s = self.load(system_id)
        try:
            if fmt == "csv":
                header, values = art_mod.row(s, type_id)
                return f"{s.artefacts[type_id].id}.csv", art_mod.to_csv(header, [values])
            return f"{s.artefacts[type_id].id}.md" if type_id in s.artefacts else "", art_mod.render(s, type_id)
        except KeyError as exc:
            raise ApiError(404, str(exc).strip("'\""))

    def export_register(self, type_id: str) -> tuple[str, str]:
        try:
            t = art_mod.get_type(type_id)
        except KeyError as exc:
            raise ApiError(404, str(exc).strip("'\""))
        return f"{t['id_prefix'].lower()}-alle.csv", art_mod.export_all(self.store.list(), type_id)

    def export_obligations(self, query: dict[str, list[str]]) -> tuple[str, str]:
        """Kravene for hele inventaret som CSV (specs/024 FR-5); `?aabne=1` giver kun åbne og igangværende."""
        only_open = (query.get("aabne") or ["0"])[0] == "1"
        rows = impl_mod.export_rows(self.store.list(), only_open)
        return ("krav-aabne.csv" if only_open else "krav-alle.csv"), art_mod.to_csv(impl_mod.EXPORT_HEADER, rows)

    # ------------------------------------------------------------------ dossier & revisionsspor
    def audit(self, system_id: str) -> dict[str, Any]:
        self.load(system_id)
        return {"events": [{"seq": e["seq"], "ts": e["ts"], "actor": e["actor"], "action": e["action"],
                            "payload": json.loads(e["payload"])} for e in self.store.events(system_id)]}

    def report(self, system_id: str) -> tuple[str, str]:
        s = self.load(system_id)
        return s.id, render(s)

    # ------------------------------------------------------------------ brugervejledning
    def guide(self) -> dict[str, Any]:
        return {"sections": guide.sections()}

    def tech_docs(self) -> dict[str, Any]:
        """Den tekniske dokumentation (specs/017) – vises i appen som brugervejledningen."""
        return {"sections": guide.sections(guide.TECH_DIR)}

    def tech_search(self, body: dict[str, Any]) -> dict[str, Any]:
        q = str(body.get("question", "")).strip()[:500]
        if not q:
            raise ApiError(400, "Skriv et søgeord")
        return {"question": q, "hits": guide.search(q, folder=guide.TECH_DIR)}

    def guide_ask(self, body: dict[str, Any]) -> dict[str, Any]:
        """Søgning (altid) + AI-svar med vejledningen som eneste grundlag (når Claude er tilgængelig og ai≠false)."""
        from ..intake.agent import AgentUnavailable
        q = str(body.get("question", "")).strip()[:500]
        if not q:
            raise ApiError(400, "Skriv et spørgsmål")
        out: dict[str, Any] = {"question": q, "hits": guide.search(q)}
        if body.get("ai", True) is False:
            return out
        try:
            out["ai"] = self.guide_answerer(q)
        except AgentUnavailable as exc:
            out["ai"] = {"available": False, "reason": str(exc)}
        return out

    def verify(self, query: dict[str, Any] | None = None) -> dict[str, Any]:
        """Verificér hash-kæden – og, med `anchor=SEQ:HASH`, at den ikke er omskrevet siden forankringen (specs/018 FR-7)."""
        anchor = (query or {}).get("anchor")
        try:
            ok, msg = self.store.verify_audit_chain(anchor=anchor)
        except ValueError as exc:
            raise ApiError(400, str(exc))
        return {"ok": ok, "message": msg, "head": self.store.head()}


# ---------------------------------------------------------------------- rutetabellen (specs/019 FR-3)
# Den ENESTE liste over API-ruter. FastAPI (`app.py`) og browser-demoen (`dispatch` nedenfor) bygges begge
# herfra, så en ny rute kun skal tilføjes ét sted. Hver handler kaldes med nøgleordene `api`, `body` (dict),
# `actor` (brugeren), `query` (forespørgselsparametre) og stiens parametre; `**_` opsamler dem, den ikke bruger.
# Download-ruter (`download` = medietype) returnerer (filnavn, indhold).

class Route(NamedTuple):
    """Én rute i rutetabellen."""
    method: str
    pattern: str                       # FastAPI-syntaks, fx /api/systems/{system_id}
    rx: re.Pattern[str]
    fn: Callable[..., Any]
    download: str | None = None        # medietype for en fil til download; None = JSON


_ROUTES: list[Route] = []
_MD, _CSV = "text/markdown; charset=utf-8", "text/csv; charset=utf-8"


def _route(method: str, pattern: str, download: str | None = None):
    rx = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", pattern) + "$")

    def deco(fn):
        _ROUTES.append(Route(method, pattern, rx, fn, download))
        return fn
    return deco


# Meta og portefølje
_route("GET", "/api/meta")(lambda api, **_: api.meta())
_route("GET", "/api/systems")(lambda api, **_: api.list_systems())
_route("POST", "/api/systems")(lambda api, actor, **_: api.create(actor))
_route("POST", "/api/reassess")(lambda api, body, actor, **_: api.reassess(body, actor))
# Fasttrack (specs/010)
_route("GET", "/api/fasttrack")(lambda api, **_: api.fasttrack_profiles())
_route("POST", "/api/fasttrack/{profile_id}")(lambda api, profile_id, body, actor, **_: api.start_fasttrack(profile_id, body, actor))
_route("POST", "/api/systems/{system_id}/fasttrack/recheck")(
    lambda api, system_id, body, actor, **_: api.recheck_fasttrack(system_id, body, actor))
_route("GET", "/api/systems/{system_id}")(lambda api, system_id, **_: api.get_system(system_id))
# Registrering
_route("PATCH", "/api/systems/{system_id}/answers")(lambda api, system_id, body, actor, **_: api.answers(system_id, body, actor))
_route("POST", "/api/systems/{system_id}/confirm")(lambda api, system_id, body, actor, **_: api.confirm(system_id, body, actor))
_route("GET", "/api/lookup/{system}")(lambda api, system, query, **_: api.lookup(system, query.get("q", "")))
_route("POST", "/api/systems/{system_id}/prefill")(lambda api, system_id, body, actor, **_: api.prefill(system_id, body, actor))
_route("POST", "/api/systems/{system_id}/chat")(lambda api, system_id, body, actor, **_: api.chat(system_id, body, actor))
# Vurdering
_route("PATCH", "/api/systems/{system_id}/obligations/{requirement_id}")(
    lambda api, system_id, requirement_id, body, actor, **_: api.obligation(system_id, requirement_id, body, actor))
_route("POST", "/api/systems/{system_id}/decisions/{kind}")(
    lambda api, system_id, kind, body, actor, **_: api.decision(system_id, kind, body, actor))
_route("GET", "/api/requirements")(lambda api, **_: api.requirements())
# Integration
_route("GET", "/api/systems/{system_id}/incident-duties")(lambda api, system_id, **_: api.incident_duties(system_id))
_route("GET", "/api/systems/{system_id}/integration")(lambda api, system_id, **_: api.integration(system_id))
_route("POST", "/api/systems/{system_id}/sync/{target}")(
    lambda api, system_id, target, body, actor, **_: api.do_sync(system_id, target, body, actor))
# Arkivering
_route("POST", "/api/systems/{system_id}/archive")(lambda api, system_id, body, actor, **_: api.archive(system_id, body, actor))
_route("POST", "/api/systems/{system_id}/restore")(lambda api, system_id, body, actor, **_: api.restore(system_id, body, actor))
# DPIA
_route("GET", "/api/systems/{system_id}/dpia")(lambda api, system_id, **_: api.get_dpia(system_id))
_route("POST", "/api/systems/{system_id}/dpia")(lambda api, system_id, actor, **_: api.create_dpia(system_id, actor))
_route("PATCH", "/api/systems/{system_id}/dpia")(lambda api, system_id, body, actor, **_: api.update_dpia(system_id, body, actor))
_route("POST", "/api/systems/{system_id}/dpia/status")(lambda api, system_id, body, actor, **_: api.dpia_status(system_id, body, actor))
_route("GET", "/api/systems/{system_id}/dpia.md", _MD)(
    lambda api, system_id, **_: (lambda did, md: (f"{did}.md", md))(*api.dpia_markdown(system_id)))
# Dokumenter (specs/007)
_route("GET", "/api/systems/{system_id}/documents")(lambda api, system_id, **_: api.documents(system_id))
_route("GET", "/api/systems/{system_id}/documents/{type_id}")(lambda api, system_id, type_id, **_: api.get_document(system_id, type_id))
_route("POST", "/api/systems/{system_id}/documents/{type_id}")(
    lambda api, system_id, type_id, actor, **_: api.create_document(system_id, type_id, actor))
_route("PATCH", "/api/systems/{system_id}/documents/{type_id}")(
    lambda api, system_id, type_id, body, actor, **_: api.update_document(system_id, type_id, body, actor))
_route("POST", "/api/systems/{system_id}/documents/{type_id}/status")(
    lambda api, system_id, type_id, body, actor, **_: api.document_status(system_id, type_id, body, actor))
_route("GET", "/api/systems/{system_id}/documents/{type_id}/export.md", _MD)(
    lambda api, system_id, type_id, **_: api.document_export(system_id, type_id, "md"))
_route("GET", "/api/systems/{system_id}/documents/{type_id}/export.csv", _CSV)(
    lambda api, system_id, type_id, **_: api.document_export(system_id, type_id, "csv"))
_route("GET", "/api/documents/{type_id}/export.csv", _CSV)(lambda api, type_id, **_: api.export_register(type_id))
# Krav for hele inventaret (specs/024)
_route("GET", "/api/obligations/export.csv", _CSV)(lambda api, query, **_: api.export_obligations(query))
# Dossier og revisionsspor
_route("GET", "/api/systems/{system_id}/audit")(lambda api, system_id, **_: api.audit(system_id))
_route("GET", "/api/systems/{system_id}/report.md", _MD)(
    lambda api, system_id, **_: (lambda sid, md: (f"{sid}-dossier.md", md))(*api.report(system_id)))
_route("GET", "/api/audit/verify")(lambda api, query, **_: api.verify(query))
# Brugervejledning og teknisk dokumentation (specs/008, specs/017)
_route("GET", "/api/guide")(lambda api, **_: api.guide())
_route("POST", "/api/guide/ask")(lambda api, body, **_: api.guide_ask(body))
_route("GET", "/api/tech-docs")(lambda api, **_: api.tech_docs())
_route("POST", "/api/tech-docs/search")(lambda api, body, **_: api.tech_search(body))


def call_route(route: Route, api: GovernanceApi, *, body: Any, actor: str, query: dict[str, str],
               params: dict[str, str]) -> Any:
    """Kald en rute med størrelseskontrol af alle input. Fejl kastes som `ApiError` (bruges af FastAPI og demoen)."""
    for value in (body, query, params):
        check_size(value)
    out = route.fn(api, body=body if isinstance(body, dict) else {}, actor=actor, query=query, **params)
    if route.download:
        api.log_export(route, actor, params, query, out[0])
    return out


def dispatch(api: GovernanceApi, method: str, url: str, body: Any = None, actor: str = "web") -> tuple[int, Any]:
    """Kald en API-rute uden HTTP-server. Returnerer (status, data); fejl som (status, {"detail": ...})."""
    parts = urlsplit(url)
    path = parts.path
    query = {k: v[0] for k, v in parse_qs(parts.query).items()}
    for route in _ROUTES:
        hit = route.rx.match(path)
        if route.method == method.upper() and hit:
            params = {k: unquote(v) for k, v in hit.groupdict().items()}
            try:
                out = call_route(route, api, body=body, actor=actor, query=query, params=params)
            except ApiError as exc:
                return exc.status, {"detail": exc.detail}
            return 200, out[1] if route.download else out   # demoen viser downloads som tekst
    return 404, {"detail": "Not Found"}
