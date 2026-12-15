"""Præsentationsneutrale visninger af et AI-system (bruges af web-API og kan bruges af andre flader)."""
from __future__ import annotations

from typing import Any

from . import config, incidents, knowledge, lifecycle
from . import implementation as impl_mod
from .artefacts import overview
from .fasttrack import status as ft_status
from .intake.engine import applicable_questions, missing_required
from .mapping import TARGETS, build_payload, payload_hash
from .models import AISystem
from .service import dpo_roles as _dpo_roles
from .store import Store

AREAS = {
    "inventory": {"label": "AI-inventar", "short": "Inventar"},
    "ai_act": {"label": "EU AI Act", "short": "AI Act"},
    "dora": {"label": "DORA", "short": "DORA"},
    "gdpr": {"label": "GDPR", "short": "GDPR"},
    "sector": {"label": "Pension & forsikring", "short": "Pension"},
}

TARGET_INFO = {
    "servicenow": {"label": "ServiceNow", "role": "ITSM · CMDB, change og hændelser"},
    "decision_focus": {"label": "Decision Focus", "role": "GRC · risici, kontroller og vurderinger"},
    "aris": {"label": "ARIS", "role": "Processer · placering og kontrolpunkter"},
    "governance_store": {"label": "Governance-store", "role": "System of record · dossier og revisionsspor"},
}

# Regulering (fra vidensbasen) -> område
REGULATION_AREA = {"EU AI Act": "ai_act", "DORA": "dora", "GDPR": "gdpr", "Pension og forsikring": "sector"}


def fact_area(fact: str) -> str:
    """Området (ai_act, dora, gdpr eller sector) for et faktum ud fra dets præfiks."""
    prefix = fact.split(".", 1)[0]
    return {"ai_act": "ai_act", "dora": "dora", "gdpr": "gdpr"}.get(prefix, "sector")


def answer_destinations() -> dict[str, list[str]]:
    """Spørgsmåls-id -> målsystemer, afledt af datamappingen (den autoritative kilde)."""
    m = knowledge.data_ownership()
    exprs: dict[str, list[str]] = {
        "servicenow": list(m["servicenow"]["fields"].values()) + [r["to"] for r in m["servicenow"].get("relations", [])],
        "decision_focus": list(m["decision_focus"]["entities"]["asset"].values()),
        "aris": list(m["aris"]["object"]["attributes"].values()) + list(m["aris"]["links"].values()),
    }
    out: dict[str, list[str]] = {}
    for target, items in exprs.items():
        for e in items:
            if isinstance(e, str) and e.startswith("answers."):
                out.setdefault(e[8:], [])
                if target not in out[e[8:]]:
                    out[e[8:]].append(target)
    return out


def meta() -> dict[str, Any]:
    """Data, som webfladen henter én gang: områder, målsystemer, spørgeskema, afsnit og hvor hvert svar sendes hen."""
    q = knowledge.questionnaire()
    dest = answer_destinations()
    return {
        "areas": AREAS,
        "targets": TARGET_INFO,
        "sections": [s.model_dump() for s in q.sections],
        "questions": [
            {**qq.model_dump(exclude={"sync_to"}), "destinations": dest.get(qq.id, [])} for qq in q.questions
        ],
        "timeline": knowledge.timeline(),
        "organisation": {"name": config.section("organisation").get("name")},
        "title": config.section("app").get("title") or "AI Governance",
        "subtitle": config.section("app").get("subtitle") or "AI Control Tower",
        "dpos": [{"user": u, "name": n} for u, n in _dpo_roles().items()],
    }


def sync_status(store: Store, system: AISystem) -> dict[str, str]:
    """Synkroniseringsstatus pr. målsystem: aldrig, ajour eller ændret siden sidste sync (sammenligner payload-hash)."""
    out = {}
    for t in TARGETS:
        st = store.get_sync(system.id, t)
        if not st:
            out[t] = "never"
        else:
            out[t] = "current" if st["payload_hash"] == payload_hash(build_payload(system, t)) else "changed"
    return out


def state(store: Store, system: AISystem) -> dict[str, Any]:
    """Hele billedet af ét system til webfladen: svar, afsnit, manglende og ubekræftede svar, klassifikation, krav,
    dokumenter, livscyklus og næste skridt.
    """
    q = knowledge.questionnaire()
    applicable = applicable_questions(system)
    app_ids = [x.id for x in applicable]
    missing = [x.id for x in missing_required(system)]
    sections = []
    total_req = total_done = 0
    for sec in q.sections:
        req = [x for x in applicable if x.section == sec.id and x.required]
        done = [x for x in req if x.id in system.answers and system.answers[x.id].confirmed]
        unconfirmed = [x.id for x in applicable if x.section == sec.id and x.id in system.answers and not system.answers[x.id].confirmed]
        total_req += len(req)
        total_done += len(done)
        sections.append({"id": sec.id, "required": len(req), "answered": len(done),
                         "complete": len(done) == len(req) and not unconfirmed, "unconfirmed": unconfirmed})
    completeness = (total_done / total_req) if total_req else 0.0
    c = system.classification
    ft = ft_status(system)
    docs = overview(system) if c else []
    cov: dict[str, Any] = {}
    for x in (ft or {}).get("coverage", []):  # første dækning pr. dokument vises
        if x.get("document"):
            cov.setdefault(x["document"], x)
    for d in docs:  # dokumenter, som platformen dækker for fasttrack-agenter (specs/010)
        if d["type"] in cov:
            d["covered"] = {k: cov[d["type"]][k] for k in ("label", "reference", "basis")}
    return {
        "system": {
            "id": system.id, "name": system.name, "version": system.version, "updated_at": system.updated_at,
            "answers": {k: a.model_dump() for k, a in system.answers.items()},
            "external_refs": system.external_refs,
            "archived": system.archived.model_dump() if system.archived else None,
            "dpia": {"id": system.dpia.id, "status": system.dpia.status, "review_due": system.dpia.review_due,
                     "needs_review": system.dpia.needs_review} if system.dpia else None,
            "artefacts": {k: {"id": a.id, "status": a.status, "needs_review": a.needs_review} for k, a in system.artefacts.items()},
            "fasttrack": ft,
            "decisions": {k: d.model_dump() for k, d in system.decisions.items()},
        },
        "applicable": app_ids,
        "sections": sections,
        "completeness": round(completeness, 3),
        "missing_required": missing,
        "classification": c.model_dump() if c else None,
        "assessment": lifecycle.assessment(system),   # specs/012 FR-2: er vurderingen aktuel?
        "incidents": incidents.overview(system.classification),   # specs/014 FR-6
        "obligations": [{**o.model_dump(), "area": REGULATION_AREA.get(o.regulation, "sector"),
                         "implementation": impl_mod.for_obligation(o)} for o in system.obligations],   # specs/024
        "tasks": impl_mod.tasks(system),
        "sync": sync_status(store, system),
        "documents": docs,
        "next_step": "registrering" if missing or any(s["unconfirmed"] for s in sections) else "vurdering",
    }


def summary(store: Store, system: AISystem) -> dict[str, Any]:
    """Én linje i porteføljen: risikoklasse, niveau, status og fremdrift."""
    st = state(store, system)
    c = system.classification
    facts = c.facts if c else {}
    obs = system.obligations
    return {
        "id": system.id,
        "name": system.name,
        "owner": system.answers["system_owner"].value if "system_owner" in system.answers else None,
        "business_unit": system.answers["business_unit"].value if "business_unit" in system.answers else None,
        "lifecycle": system.answers["lifecycle_stage"].value if "lifecycle_stage" in system.answers else None,
        # Mangler de afgørende svar, er klassen "undetermined" (Ikke fastlagt) – samme som i vurderingen
        "risk_class": facts.get("ai_act.risk_class"),
        "fasttrack": (st["system"]["fasttrack"] or {}).get("state"),
        "dora_cif": facts.get("dora.supports_cif"),
        "dora_cif_unknown": facts.get("dora.cif_unknown"),
        "dpia": facts.get("gdpr.dpia_required"),
        "dpia_status": facts.get("gdpr.dpia_status"),
        "status": c.status if c else None,
        "reconfirm": sum(1 for o in obs if o.reconfirm),
        "stale": not st["assessment"]["current"],
        "tier": c.governance_tier if c else None,
        "open_points": len(c.open_points) if c else 0,
        "completeness": st["completeness"],
        "obligations_total": len(obs),
        "obligations_done": sum(1 for o in obs if o.status in ("implemented", "not_applicable")),
        "sync": st["sync"],
        "next_step": st["next_step"],
        "updated_at": system.updated_at,
        "archived": system.archived.model_dump() if system.archived else None,
    }


def integration(store: Store, system: AISystem) -> dict[str, Any]:
    """Integrationsvisningen: indholdet til hvert målsystem, hvilke felter der ejes hvor, og synkroniseringsstatus."""
    m = knowledge.data_ownership()
    status = sync_status(store, system)
    targets = {}
    for t in TARGETS:
        payload = build_payload(system, t)
        st = store.get_sync(system.id, t)
        if t == "servicenow":
            fields = [{"field": k, "value": v} for k, v in payload["record"].items()]
            fields += [{"field": f"Relation: {r['type']}", "value": r["to"]} for r in payload["relations"]]
            extra = {"table": payload["table"], "rules": m["servicenow"].get("operational_rules", [])}
        elif t == "decision_focus":
            fields = [{"field": k, "value": v} for k, v in payload["asset"].items()]
            extra = {"assessments": payload["requirement_assessments"]}
        else:
            fields = [{"field": k, "value": v} for k, v in payload["attributes"].items()]
            fields += [{"field": "Proceslink", "value": p} for p in payload["process_links"]]
            if payload.get("business_service"):
                fields.append({"field": "Forretningsservice", "value": payload["business_service"]})
            extra = {"object_type": payload["object_type"], "control_points": payload["required_control_points"],
                     "rules": m["aris"].get("modelling_requirements", [])}
        targets[t] = {
            **TARGET_INFO[t], "purpose": m[t]["purpose"], "status": status[t], "fields": fields,
            "external_id": st["external_id"] if st else None, "synced_at": st["synced_at"] if st else None, **extra,
        }
    c = system.classification
    kept = {
        **TARGET_INFO["governance_store"], "purpose": m["governance_store"]["purpose"],
        "items": [
            {"label": "Svar i alt", "value": len(system.answers)},
            {"label": "Klassifikationsbegrundelser", "value": len(c.rationale) if c else 0},
            {"label": "Gældende krav med status", "value": len(system.obligations)},
            {"label": "Hændelser i revisionsspor", "value": sum(1 for _ in store.events(system.id))},
        ],
        "store_only_answers": [k for k in system.answers if k not in answer_destinations()],
    }
    return {"targets": targets, "governance_store": kept}
