"""Afledning af gældende krav (obligations) ud fra klassifikationsfakta.

Kravets anvendelse i tid (specs/011 FR-3):
- `future`: vurderingsdatoen ligger før kravets `applies_from` – vises med "Gælder fra" og en forberedende kontrol
- `not_applicable_transitional`: en overgangsregel fritager systemet (fx AI Act art. 111(2))
- `current`: kravet gælder nu
Et krav, hvis definition er ændret, efter dets status blev sat, markeres `reconfirm` ("skal genbekræftes").
"""
from __future__ import annotations

import re
from datetime import date

from . import knowledge
from .conditions import evaluate
from .models import Classification, Obligation

TRANSITIONAL_FACTS = {"aia_111_2": "ai_act.legacy_111_2"}


def derive(classification: Classification, previous: list[Obligation] | None = None,
           as_of: date | str | None = None) -> list[Obligation]:
    """Returnér gældende krav. Status fra tidligere vurderinger bevares for krav, der stadig gælder."""
    prev = {o.requirement_id: o for o in (previous or [])}
    when = str(as_of or classification.as_of or date.today().isoformat())[:10]
    facts = classification.facts
    result: list[Obligation] = []
    for req in knowledge.requirements():
        if not evaluate(req.applies_when, facts):
            continue
        if req.applies_until and when > req.applies_until:
            continue
        if req.transitional and facts.get(TRANSITIONAL_FACTS.get(req.transitional, ""), False):
            applicability = "not_applicable_transitional"
        elif req.applies_from and when < req.applies_from:
            applicability = "future"
        else:
            applicability = "current"
        h = knowledge.definition_hash(req)
        old = prev.get(req.id)
        status = old.status if old else "open"
        status_hash = (old.status_hash or old.definition_hash) if old else None
        reconfirm = bool(old and status != "open" and status_hash and status_hash != h)
        result.append(
            Obligation(
                requirement_id=req.id,
                regulation=req.regulation,
                reference=req.reference,
                title=req.title,
                control=req.control,
                evidence=req.evidence,
                system_of_record=req.system_of_record,
                operational_system=req.operational_system,
                severity=req.severity,
                status=status,
                applicability=applicability,
                applies_from=req.applies_from,
                preparation=(req.preparation or f"Forbered kontrollen, så den er på plads senest {req.applies_from}.")
                if applicability == "future" else None,
                source_type=req.source_type,
                verification=req.verification,
                scope=req.scope,
                definition_hash=h,
                status_hash=status_hash if status != "open" else None,
                reconfirm=reconfirm,
                evidence_ref=old.evidence_ref if old else None,
                status_note=old.status_note if old else None,
            )
        )
    order = {"critical": 0, "high": 1, "normal": 2}
    appl = {"current": 0, "future": 1, "not_applicable_transitional": 2}
    return sorted(result, key=lambda o: (appl[o.applicability], order.get(o.severity, 9), o.regulation,
                                         _natural(o.requirement_id)))


def _natural(s: str) -> list:
    """Naturlig sortering: AIA-ART4 før AIA-ART10."""
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", s)]
