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
from itertools import product

from .conditions import evaluate
from .intake.engine import stale_answers
from .models import AISystem, Answer, Issue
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
        if stale and _holds_under_pending(system, lambda s: dpia_basis(s) == d.approved_basis):
            stale = False
            _provisional_point(system, "DPIA'en")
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
        if stale and _holds_under_pending(system, lambda s, tid=tid, b=a.approved_basis: artefact_basis(s, tid) == b):
            stale = False
            _provisional_point(system, t["short"])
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


# ---------------------------------------------------------------------- nye spørgsmål (specs/014 FR-1)
_STALE_DECISION = {"art6_3": "art6_3_decision_stale", "art111_2": "art111_2_decision_stale",
                   "dpia_screening": "dpia_decision_stale"}
_MAX_COMBINATIONS = 32


def pending_questions(values: dict[str, Any]) -> list[tuple[str, list[Any]]]:
    """Relevante, påkrævede spørgsmål uden svar, som har et endeligt antal svarmuligheder."""
    out = []
    for q in knowledge.questionnaire().questions:
        if not q.required or values.get(q.id) not in (None, "", []) or not evaluate(q.when, values):
            continue
        if q.type == "bool":
            out.append((q.id, [True, False]))
        elif q.type == "choice" and q.options:
            out.append((q.id, list(q.options)))
    return out


def _alternatives(values: dict[str, Any]):
    """Mulige svar på de ubesvarede spørgsmål (højst _MAX_COMBINATIONS kombinationer)."""
    pend = pending_questions(values)
    if not pend:
        return
    n = 1
    for _, opts in pend:
        n *= len(opts)
    if n > _MAX_COMBINATIONS:
        return
    ids = [q for q, _ in pend]
    for combo in product(*(opts for _, opts in pend)):
        yield dict(zip(ids, combo))


def provisional_decisions(values: dict[str, Any], decisions: dict, as_of, c) -> frozenset[str]:
    """Beslutninger, der ellers ville bortfalde, men stadig holder under et svar på de ubesvarede spørgsmål. De
    gælder foreløbigt, så et nyt påkrævet spørgsmål ikke i sig selv omstøder Legals eller den dataansvarliges
    beslutninger (R4-01). Når spørgsmålet er besvaret, afgør svaret det."""
    stale = {k for k, iid in _STALE_DECISION.items() if any(i.id == iid for i in c.issues)}
    if not stale:
        return frozenset()
    held: set[str] = set()
    for alt in _alternatives(values):
        c2 = classify({**values, **alt}, decisions, as_of=as_of)
        held |= {k for k in stale if not any(i.id == _STALE_DECISION[k] for i in c2.issues)}
        if held == stale:
            break
    return frozenset(held)


def _holds_under_pending(system: AISystem, check) -> bool:
    """Holder godkendelsens grundlag, hvis de ubesvarede spørgsmål besvares på en af de mulige måder?"""
    excluded = stale_answers(system)
    values = {k: a.value for k, a in system.answers.items() if k not in excluded}
    for alt in _alternatives(values):
        s = system.model_copy(deep=True)
        for k, v in alt.items():
            s.answers[k] = Answer(value=v, source="user")
        s.classification = classify({**values, **alt}, s.decisions, as_of=system.classification.as_of if system.classification else None)
        s.obligations = derive(s.classification, s.obligations)
        if check(s):
            return True
    return False


def _provisional_point(system: AISystem, what: str) -> None:
    c = system.classification
    if c is None:
        return
    names = ", ".join(q for q, _ in pending_questions({k: a.value for k, a in system.answers.items()}))
    msg = (f"{what} er godkendt, før nye spørgsmål kom til ({names}). Godkendelsen gælder foreløbigt – ændrer svarene "
           "grundlaget, skal den genbekræftes.")
    if msg not in c.open_points:
        c.open_points.append(msg)


# ---------------------------------------------------------------------- genberegning (FR-2)
def recompute(system: AISystem, as_of: date | str | None = None) -> tuple[list[str], list[str], list[str]]:
    """Genberegn klassifikation, krav, platformsdækning og godkendelsers gyldighed.

    Svar på spørgsmål, der (endnu) ikke er relevante, bevares, men indgår ikke. Returnerer
    (udeladte spørgsmål, godkendelser der netop er blevet forældede, fasttrack-svar tilføjet fra en udvidet profil)."""
    migrated = ft_mod.migrate(system)
    excluded = stale_answers(system)
    values = {k: a.value for k, a in system.answers.items() if k not in excluded}
    c = classify(values, system.decisions, as_of=as_of)
    held = provisional_decisions(values, system.decisions, as_of, c)
    system.classification = classify(values, system.decisions, as_of=as_of, provisional=held) if held else c
    system.obligations = derive(system.classification, system.obligations)
    ft_mod.apply_coverage(system)  # platformsdækning ved aktivt fasttrack (specs/010)
    newly = apply_approvals(system)
    return excluded, newly, migrated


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


_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _passed_dates(system: AISystem, then: str | None, now: str | None) -> list[str]:
    """Datoer i svarene, der er passeret mellem vurderingen og i dag (specs/014 FR-9) – fx en planlagt ibrugtagning."""
    if not then or not now:
        return []
    qmap = knowledge.questionnaire().by_id()
    out = []
    for qid, a in sorted(system.answers.items()):
        q = qmap.get(qid)
        d = str(a.value or "").strip()[:10]
        if q is None or not _ISO_DATE.fullmatch(d):
            continue
        if then[:10] < d <= now[:10]:
            out.append(f"Datoen i '{q.text}' ({d}) er passeret siden vurderingen den {then} – det kan ændre, hvilke regler "
                       "der gælder (fx art. 111(2)).")
    return out


def assessment(system: AISystem, today: date | str | None = None) -> dict[str, Any]:
    """Er den gemte vurdering aktuel? Genberegner i hukommelsen og sammenligner med det gemte resultat."""
    c = system.classification
    if c is None or system.archived:
        return {"current": True, "reasons": []}
    fresh = system.model_copy(deep=True)
    _, _, migrated = recompute(fresh, today)
    if not migrated and fingerprint(fresh) == fingerprint(system):
        return {"current": True, "reasons": []}
    reasons: list[str] = []
    if migrated:
        reasons.append("Fasttrack-profilen er udvidet med faste svar: " + ", ".join(migrated) + ".")
    new_rv = fresh.classification.rule_version
    if c.rule_version != new_rv:
        reasons.append(f"Vidensbasen er ændret siden vurderingen (regelversion {c.rule_version} → {new_rv}).")
    old_app = {o.requirement_id: o.applicability for o in system.obligations}
    now_current = [o.requirement_id for o in fresh.obligations
                   if o.applicability == "current" and old_app.get(o.requirement_id) == "future"]
    if now_current:
        reasons.append(f"{len(now_current)} krav gælder nu, men var kommende ved vurderingen den {c.as_of}.")
    reasons += _passed_dates(system, c.as_of, fresh.classification.as_of)
    if fresh.classification.status != c.status:
        reasons.append(f"Status ændres ved genberegning: {c.status} → {fresh.classification.status}.")
    stale = ([("DPIA" if fresh.dpia and fresh.dpia.needs_review and not (system.dpia and system.dpia.needs_review) else None)]
             + [k for k, a in fresh.artefacts.items() if a.needs_review and not system.artefacts[k].needs_review])
    stale = [s for s in stale if s]
    if stale:
        reasons.append("Godkendelser er forældede: " + ", ".join(stale) + ".")
    if not reasons:
        reasons.append("Resultatet ændres ved genberegning med dagens dato.")
    return {"current": False, "reasons": reasons, "as_of": c.as_of, "rule_version": c.rule_version,
            "current_rule_version": new_rv}
