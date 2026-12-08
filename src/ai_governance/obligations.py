"""Afledning af gældende krav (obligations) ud fra klassifikationsfakta."""
from __future__ import annotations

import re

from . import knowledge
from .conditions import evaluate
from .models import Classification, Obligation


def derive(classification: Classification, previous: list[Obligation] | None = None) -> list[Obligation]:
    """Returnér gældende krav. Status fra tidligere vurderinger bevares for krav, der stadig gælder."""
    prev_status = {o.requirement_id: o.status for o in (previous or [])}
    result: list[Obligation] = []
    for req in knowledge.requirements():
        if not evaluate(req.applies_when, classification.facts):
            continue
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
                status=prev_status.get(req.id, "open"),
            )
        )
    order = {"critical": 0, "high": 1, "normal": 2}
    return sorted(result, key=lambda o: (order.get(o.severity, 9), o.regulation, _natural(o.requirement_id)))


def _natural(s: str) -> list:
    """Naturlig sortering: AIA-ART4 før AIA-ART10."""
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", s)]
