"""Byg payloads til målsystemerne ud fra dataejerskabs-mappingen.

Kun felter, der er udtrykkeligt mappet i knowledge/mappings/data_ownership.yaml, forlader
governance-store. Alt andet bliver i store.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from . import knowledge
from .models import AISystem

TARGETS = ("servicenow", "decision_focus", "aris")


def resolve(expr: str, system: AISystem) -> Any:
    """Slå et kildeudtryk fra `knowledge/mappings/data_ownership.yaml` op på systemet.

    Kun disse udtryk findes: `const:`, `answers.<id>`, `facts.<navn>`, `record.<felt>` og `obligations`. Et ukendt
    udtryk er en fejl (ValueError) – så kan mappingen ikke sende felter, den ikke har fået lov til (CLAUDE.md: kun
    felter i data_ownership.yaml må sendes til målsystemer).
    """
    if expr.startswith("const:"):
        raw = expr[6:]
        return {"true": True, "false": False}.get(raw, raw)
    if expr.startswith("answers."):
        a = system.answers.get(expr[8:])
        return a.value if a else None
    if expr.startswith("facts."):
        return (system.classification.facts if system.classification else {}).get(expr[6:])
    if expr == "record.id":
        return system.id
    if expr == "record.version":
        return system.version
    if expr == "record.governance_tier":
        return system.classification.governance_tier if system.classification else None
    if expr == "record.classification_status":
        return system.classification.status if system.classification else None
    if expr == "record.rule_version":
        return system.classification.rule_version if system.classification else None
    if expr == "record.dpia_status":   # specs/012 FR-1: forældet godkendelse sendes som needs_review
        return ("needs_review" if system.dpia.needs_review else system.dpia.status) if system.dpia else None
    if expr == "record.dpia_id":
        return system.dpia.id if system.dpia else None
    if expr == "record.dpia_review_due":
        return system.dpia.review_due if system.dpia else None
    if expr.startswith("record.artefact."):        # record.artefact.<type>.<status|id|review_due>
        type_id, _, field = expr[16:].partition(".")
        a = system.artefacts.get(type_id)
        if a and field == "status" and a.needs_review:
            return "needs_review"
        return getattr(a, field) if a and field in ("status", "id", "review_due") else None
    if expr == "obligations":
        return [o.model_dump(mode="json") for o in system.obligations]
    raise ValueError(f"Ukendt kildeudtryk i mapping: {expr}")


def _fields(spec: dict[str, str], system: AISystem) -> dict[str, Any]:
    out = {}
    for target_field, expr in spec.items():
        v = resolve(expr, system)
        if v is None:
            continue
        if isinstance(v, list) and target_field.startswith(("u_", "AT_")):
            v = ", ".join(map(str, v))
        out[target_field] = v
    return out


def build_payload(system: AISystem, target: str) -> dict[str, Any]:
    """Byg det indhold, der sendes til målsystemet `target` (servicenow, decision_focus eller aris), ud fra mappingen."""
    m = knowledge.data_ownership()
    if target == "servicenow":
        spec = m["servicenow"]
        return {
            "table": spec["table"],
            "record": _fields(spec["fields"], system),
            "relations": [
                {"type": r["type"], "to": resolve(r["to"], system)}
                for r in spec.get("relations", []) if resolve(r["to"], system)
            ],
        }
    if target == "decision_focus":
        spec = m["decision_focus"]["entities"]
        asset = _fields(spec["asset"], system)
        assessments = [
            {
                "asset_ref": system.id,
                "requirement_id": o.requirement_id,
                "regulation": o.regulation,
                "reference": o.reference,
                "title": o.title,
                "control": o.control,
                "evidence_required": o.evidence,
                "status": o.status,
                "applicability": o.applicability,
                "applies_from": o.applies_from,
                "source_type": o.source_type,
                "severity": o.severity,
                "control_owner_system": o.system_of_record,
                "evidence_ref": o.evidence_ref or "",     # hvor evidensen ligger (specs/024)
                "status_note": o.status_note or "",
            }
            for o in system.obligations
        ]
        assessments.sort(key=lambda a: a["requirement_id"])  # stabil rækkefølge → hash ændres kun ved reelle ændringer
        return {"asset": asset, "requirement_assessments": assessments}
    if target == "aris":
        spec = m["aris"]
        processes = resolve(spec["links"]["processes"], system)
        proc_list = [p.strip() for p in str(processes).replace(";", ",").split(",") if p.strip()] if processes else []
        facts = system.classification.facts if system.classification else {}
        controls = []
        if facts.get("ai_act.risk_class") == "high" or facts.get("gdpr.art22"):
            controls.append({"type": "human_oversight", "description": resolve("answers.human_oversight", system)})
        if facts.get("dora.supports_cif"):
            controls.append({"type": "manual_fallback", "description": resolve("answers.fallback_procedure", system)})
        return {
            "object_type": spec["object"]["type"],
            "attributes": _fields(spec["object"]["attributes"], system),
            "process_links": proc_list,
            "business_service": resolve(spec["links"]["business_service"], system),
            "required_control_points": controls,
        }
    raise ValueError(f"Ukendt mål: {target}")


def payload_hash(payload: dict[str, Any]) -> str:
    """SHA-256 af indholdet i kanonisk JSON – grundlaget for "uændret siden sidste sync" (idempotens)."""
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()
