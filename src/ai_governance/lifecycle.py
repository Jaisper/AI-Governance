"""Livscyklus: godkendelser og vurderinger, der forældes (specs/012-lifecycle).

- En godkendelse (DPIA eller udløst dokument) er kun gyldig for det grundlag, den blev givet på (FR-1).
- En vurdering er kun aktuel, hvis en genberegning i dag med den gældende vidensbase giver samme resultat (FR-2).

Modulet ændrer ikke klassifikationsreglerne – det sammenligner grundlag og resultater.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from typing import Any

from . import artefacts as art_mod
from . import fasttrack as ft_mod
from . import knowledge
from .classification import classify, status_from
from .intake.engine import stale_answers
from .models import AISystem, Issue
from .obligations import derive

_A = re.compile(r"\{a:([a-z0-9_]+)\}")
_F = re.compile(r"\{f:([^{}]+)\}")


def digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()[:16]


# ---------------------------------------------------------------------- grundlag for godkendelser (FR-1)
def _refs(node: Any, out: dict[str, set[str]]) -> None:
    """Saml de svar, fakta og krav, en dokumenttype bygger på (pladsholdere, prefill og betingelser)."""
    if isinstance(node, str):
        out["a"].update(_A.findall(node))
        out["f"].update(_F.findall(node))
    elif isinstance(node, list):
        for v in node:
            _refs(v, out)
    elif isinstance(node, dict):
        for k, v in node.items():
            if k == "prefill" and isinstance(v, list):
                out["a"].update(str(x) for x in v)
            elif k == "fact" and isinstance(v, str):
                if v.startswith("answers."):
                    out["a"].add(v.removeprefix("answers."))
                elif v.startswith("req."):
                    out["req"].add(v.removeprefix("req."))
                elif not v.startswith(("doc.", "dpia.")):   # andre dokumenters status er ikke grundlag
                    out["f"].add(v)
            else:
                _refs(v, out)


def _values(system: AISystem, refs: dict[str, set[str]]) -> dict[str, Any]:
    answers = system.answer_values()
    facts = system.classification.facts if system.classification else {}
    obs = {o.requirement_id for o in system.obligations}
    return {"answers": {k: answers.get(k) for k in sorted(refs["a"])},
            "facts": {k: facts.get(k) for k in sorted(refs["f"])},
            "requirements": {k: k in obs for k in sorted(refs["req"])}}


def dpia_basis(system: AISystem) -> str:
    """DPIA: screeningens grundlag og svarene på skabelonens forudfyldte spørgsmål."""
    refs: dict[str, set[str]] = {"a": set(), "f": set(), "req": set()}
    _refs(knowledge.dpia_template()["sections"], refs)
    facts = system.classification.facts if system.classification else {}
    return digest({"screening": facts.get("gdpr.dpia_basis"), **_values(system, refs)})


def artefact_basis(system: AISystem, type_id: str) -> str:
    """Dokument: om det stadig udløses, og de svar, fakta og krav, dokumenttypen bygger på."""
    t = art_mod.get_type(type_id)
    refs: dict[str, set[str]] = {"a": set(), "f": set(), "req": set()}
    _refs(t, refs)
    return digest({"triggered": art_mod.is_triggered(t, system), **_values(system, refs)})


def _stale_issue(system: AISystem, key: str, message: str, ref: str) -> None:
    c = system.classification
    if c is not None:
        c.issues.append(Issue(kind="legal_review", id=f"approval_stale.{key}", message=message, reference=ref))
        if message not in c.open_points:
            c.open_points.append(message)


def apply_approvals(system: AISystem) -> list[str]:
    """Markér godkendelser, hvis grundlag er ændret (`needs_review`). Returnerer dem, der er blevet forældede nu.

    Godkendelser fra før specs/012 har intet gemt grundlag – de får det aktuelle grundlag ved første genberegning."""
    newly: list[str] = []
    d = system.dpia
    if d is not None and d.status == "approved":
        cur = dpia_basis(system)
        if d.approved_basis is None:
            d.approved_basis = cur
        stale = cur != d.approved_basis
        if stale and not d.needs_review:
            newly.append("dpia")
        d.needs_review = stale
        if stale:
            _stale_issue(system, "dpia", "DPIA'en er godkendt på et andet grundlag – svarene eller screeningen er ændret siden "
                         "godkendelsen. Genåbn, gennemgå og godkend den igen (GDPR art. 35(11)).", "GDPR art. 35(11)")
            _reconfirm(system, {"GDPR-ART35"})
    elif d is not None:
        d.needs_review = False
    for tid, a in system.artefacts.items():
        if a.status != "approved":
            a.needs_review = False
            continue
        try:
            t = art_mod.get_type(tid)
        except KeyError:
            continue
        cur = artefact_basis(system, tid)
        if a.approved_basis is None:
            a.approved_basis = cur
        stale = cur != a.approved_basis
        if stale and not a.needs_review:
            newly.append(tid)
        a.needs_review = stale
        if stale:
            ref = "AI Act art. 27(2)" if tid == "fria" else t.get("reference", "")
            _stale_issue(system, tid, f"{t['short']} er godkendt på et andet grundlag – svarene eller vurderingen er ændret "
                         "siden godkendelsen. Genåbn, gennemgå og godkend dokumentet igen.", ref)
            _reconfirm(system, set(t.get("satisfies") or []))
    if system.classification is not None:
        system.classification.status = status_from(system.classification.issues)
    return newly


def _reconfirm(system: AISystem, ids: set[str]) -> None:
    for o in system.obligations:
        if o.requirement_id in ids and o.status != "open":
            o.reconfirm = True


def approval_basis(system: AISystem, kind: str) -> str:
    return dpia_basis(system) if kind == "dpia" else artefact_basis(system, kind)


# ---------------------------------------------------------------------- genberegning (FR-2)
def recompute(system: AISystem, as_of: date | str | None = None) -> tuple[list[str], list[str]]:
    """Genberegn klassifikation, krav, platformsdækning og godkendelsers gyldighed.

    Svar på spørgsmål, der (endnu) ikke er relevante, bevares, men indgår ikke. Returnerer
    (udeladte spørgsmål, godkendelser der netop er blevet forældede)."""
    excluded = stale_answers(system)
    values = {k: a.value for k, a in system.answers.items() if k not in excluded}
    system.classification = classify(values, system.decisions, as_of=as_of)
    system.obligations = derive(system.classification, system.obligations)
    ft_mod.apply_coverage(system)  # platformsdækning ved aktivt fasttrack (specs/010)
    newly = apply_approvals(system)
    return excluded, newly


def fingerprint(system: AISystem) -> str:
    """Resultatet af vurderingen – uden vurderingsdatoen."""
    c = system.classification
    if c is None:
        return ""
    return digest({
        "rule_version": c.rule_version, "facts": c.facts, "status": c.status, "tier": c.governance_tier,
        "issues": sorted(i.id for i in c.issues), "open_points": c.open_points,
        "obligations": [(o.requirement_id, o.applicability, o.status, o.reconfirm) for o in system.obligations],
        "dpia": system.dpia.needs_review if system.dpia else None,
        "artefacts": {k: a.needs_review for k, a in system.artefacts.items()},
    })


def assessment(system: AISystem, today: date | str | None = None) -> dict[str, Any]:
    """Er den gemte vurdering aktuel? Genberegner i hukommelsen og sammenligner med det gemte resultat."""
    c = system.classification
    if c is None or system.archived:
        return {"current": True, "reasons": []}
    fresh = system.model_copy(deep=True)
    recompute(fresh, today)
    if fingerprint(fresh) == fingerprint(system):
        return {"current": True, "reasons": []}
    reasons: list[str] = []
    new_rv = fresh.classification.rule_version
    if c.rule_version != new_rv:
        reasons.append(f"Vidensbasen er ændret siden vurderingen (regelversion {c.rule_version} → {new_rv}).")
    old_app = {o.requirement_id: o.applicability for o in system.obligations}
    now_current = [o.requirement_id for o in fresh.obligations
                   if o.applicability == "current" and old_app.get(o.requirement_id) == "future"]
    if now_current:
        reasons.append(f"{len(now_current)} krav gælder nu, men var kommende ved vurderingen den {c.as_of}.")
    stale = ([("DPIA" if fresh.dpia and fresh.dpia.needs_review and not (system.dpia and system.dpia.needs_review) else None)]
             + [k for k, a in fresh.artefacts.items() if a.needs_review and not system.artefacts[k].needs_review])
    stale = [s for s in stale if s]
    if stale:
        reasons.append("Godkendelser er forældede: " + ", ".join(stale) + ".")
    if not reasons:
        reasons.append("Resultatet ændres ved genberegning med dagens dato.")
    return {"current": False, "reasons": reasons, "as_of": c.as_of, "rule_version": c.rule_version,
            "current_rule_version": new_rv}
