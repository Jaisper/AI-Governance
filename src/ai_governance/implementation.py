"""Vejledning i at implementere et krav i det system, der ejer det (specs/024).

Status vedligeholdes i AI Governance og sendes til Decision Focus (model a). Vejledningen kommer fra
`knowledge/mappings/implementation.yaml`: systemets standardtekst, evt. erstattet af en tekst for det enkelte krav, og
de dokumenter eller beslutninger her i løsningen, der opfylder kravet automatisk.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from . import artefacts as art_mod
from . import knowledge
from .models import AISystem, Obligation

# Krav, som en DPIA eller en beslutning her i løsningen opfylder (ud over dokumenttypernes `satisfies`)
_BUILT_IN = {"GDPR-ART35": "DPIA (godkendt af den dataansvarlige)",
             "GDPR-DPIA-SCREEN": "DPIA-beslutningen under Vurdering"}

# Status, der kræver en henvisning eller en begrundelse (FR-3)
NEEDS_EVIDENCE = "implemented"
NEEDS_NOTE = "not_applicable"


@lru_cache
def guide() -> dict[str, Any]:
    """Vejledningen fra vidensbasen."""
    return knowledge._load(knowledge.knowledge_dir() / "mappings" / "implementation.yaml")


def _documents(requirement_id: str) -> list[str]:
    """Dokumenter og beslutninger her, der sætter kravet til Implementeret, når de er godkendt."""
    out = [t["short"] for t in sorted(art_mod.types().values(), key=lambda t: t.get("order", 0))
           if requirement_id in (t.get("satisfies") or [])]
    return out + ([_BUILT_IN[requirement_id]] if requirement_id in _BUILT_IN else [])


def for_obligation(ob: Obligation) -> dict[str, Any]:
    """Hvor, hvem, trin og evidens for et krav."""
    g = guide()
    sys = g["systems"][ob.system_of_record]
    own = (g.get("requirements") or {}).get(ob.requirement_id) or {}
    return {
        "system": ob.system_of_record,
        "system_title": sys["title"],
        "where": own.get("description") or sys["description"],
        "who": own.get("summary") or sys["summary"],
        "steps": own.get("guidance") or sys["guidance"],
        "evidence_label": sys["label"],
        "documents": _documents(ob.requirement_id),
    }


def tasks(system: AISystem) -> list[dict[str, Any]]:
    """Åbne og igangværende krav, der gælder nu, samlet pr. system (opgaveoverblik, FR-4)."""
    g = guide()["systems"]
    out = []
    for target, info in g.items():
        obs = [o for o in system.obligations if o.system_of_record == target and o.applicability == "current"]
        todo = [o for o in obs if o.status in ("open", "in_progress")]
        out.append({"system": target, "title": info["title"], "who": info["summary"], "total": len(obs),
                    "open": sum(o.status == "open" for o in todo), "in_progress": sum(o.status == "in_progress" for o in todo)})
    return out


EXPORT_HEADER = ["AI-system-id", "AI-system", "Systemejer", "Krav-id", "Krav", "Status", "Gælder fra", "Ejes i",
                 "Hvem", "Evidens (henvisning)", "Note"]
STATUS_LABEL = {"open": "Åben", "in_progress": "I gang", "implemented": "Implementeret", "not_applicable": "Ikke relevant"}


def export_rows(systems: list[AISystem], only_open: bool = False) -> list[list[str]]:
    """Kravene for hele inventaret – én linje pr. krav (FR-5). Arkiverede systemer er udeladt."""
    rows = []
    for s in systems:
        if s.archived:
            continue
        owner = s.answers.get("system_owner")
        for o in s.obligations:
            if only_open and o.status not in ("open", "in_progress"):
                continue
            impl = for_obligation(o)
            rows.append([s.id, s.name, str(owner.value) if owner else "", o.requirement_id, o.title,
                         STATUS_LABEL.get(o.status, o.status), o.applies_from or "", impl["system_title"], impl["who"],
                         o.evidence_ref or "", o.status_note or ""])
    return rows
