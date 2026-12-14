"""Fasttrack for lavrisiko-agenter bygget af medarbejdere (specs/010-fasttrack).

Fasttracket forkorter kun registreringen: det afgør, hvilke svar der skrives. Klassifikationen sker
bagefter med de samme regler som for alle andre systemer.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from . import config, knowledge
from .models import AISystem, Answer

CHECK_VALUES = ("yes", "no", "unknown")


class FastTrackError(ValueError):
    """Fasttracket kan ikke bruges eller er udfyldt forkert (vises for brugeren)."""
    pass


def normalise_checks(profile: dict[str, Any], checks: dict[str, Any]) -> dict[str, str]:
    """Alle stopspørgsmål skal besvares med yes / no / unknown."""
    ids = [c["id"] for c in profile["checks"]]
    unknown_ids = sorted(set(checks) - set(ids))
    if unknown_ids:
        raise FastTrackError(f"Ukendte stopspørgsmål: {', '.join(unknown_ids)}")
    missing = [i for i in ids if checks.get(i) is None]
    if missing:
        raise FastTrackError(f"Besvar alle stopspørgsmål – {len(missing)} mangler")
    out = {}
    for i in ids:
        v = str(checks[i]).strip().lower()
        v = {"ja": "yes", "nej": "no", "ved ikke": "unknown", "true": "yes", "false": "no"}.get(v, v)
        if v not in CHECK_VALUES:
            raise FastTrackError(f"{i}: svar ja, nej eller ved ikke")
        out[i] = v
    return out


def evaluate(profile: dict[str, Any], checks: dict[str, str]) -> tuple[bool, list[str]]:
    """Fasttrack kun ved "nej" til alle stopspørgsmål. "Ja" og "ved ikke" henviser (konservativt)."""
    reasons = []
    for c in profile["checks"]:
        v = checks[c["id"]]
        if v != "no":
            prefix = "Ved ikke" if v == "unknown" else "Ja"
            reasons.append(f"{prefix}: {c['reason']} ({c['reference']})")
    return not reasons, reasons


def broken_answers(system: AISystem, profile: dict[str, Any]) -> list[str]:
    """Svar sat af fasttracket, som siden er ændret eller fjernet."""
    out = []
    for qid, value in profile["pass_answers"].items():
        a = system.answers.get(qid)
        if a is None or a.value != value:
            out.append(qid)
    return out


def coverage_refs(profile_id: str) -> dict[str, str | None]:
    """Organisationens referencer til platformsdækningen (config/settings.yaml → fasttrack.<profil>)."""
    cfg = config.section("fasttrack").get(profile_id) or {}
    return {k: (str(v).strip() or None) if v else None for k, v in cfg.items()}


def coverage(profile: dict[str, Any]) -> list[dict[str, Any]]:
    """Hvad platformen dækker for profilen (fx Copilot Studio), med Compliance' reference, hvis den er angivet."""
    refs = coverage_refs(profile["id"])
    return [{**c, "reference": refs.get(c["key"])} for c in profile.get("platform_coverage") or []]


def _state(system: AISystem, profile: dict[str, Any] | None) -> tuple[str, list[str]]:
    ft = system.fasttrack
    broken = broken_answers(system, profile) if profile and ft.outcome == "passed" else []
    return ("referred" if ft.outcome == "referred" else "lapsed" if broken else "active"), broken


def migrate(system: AISystem) -> list[str]:
    """Nye nøgler i profilens faste svar (fx et nyt påkrævet spørgsmål) tilføjes et aktivt fasttrack, der mangler dem
    (specs/014 FR-1). Kun manglende svar – et svar, brugeren har ændret, røres ikke. Returnerer de tilføjede id'er."""
    ft = system.fasttrack
    if ft is None or ft.outcome != "passed":
        return []
    try:
        profile = knowledge.fasttrack_profile(ft.profile)
    except KeyError:
        return []
    fixed = {**profile["platform_answers"], **profile["pass_answers"]}
    added = []
    for qid, value in fixed.items():
        if qid not in system.answers:
            note = (profile.get("answer_notes") or {}).get(qid) or profile.get("answer_note")
            system.answers[qid] = Answer(value=value, source="fasttrack", confirmed=True,
                                         note=f"{note} (tilføjet, da fasttrack-profilen blev udvidet)" if note else None)
            added.append(qid)
    return added


def apply_coverage(system: AISystem) -> list[str]:
    """Markér platformsdækkede krav som implementeret, mens fasttracket er aktivt – og fjern markeringen igen,
    når det ikke længere er det. Returnerer de krav, der blev ændret."""
    ft = system.fasttrack
    if ft is None:
        return []
    try:
        profile = knowledge.fasttrack_profile(ft.profile)
    except KeyError:
        return []
    state, _ = _state(system, profile)
    want = {c["requirement"] for c in coverage(profile) if c["reference"] and c.get("requirement")} if state == "active" else set()
    changed, covered = [], set()
    for o in system.obligations:
        rid = o.requirement_id
        if rid in want and o.status == "open":
            o.status = "implemented"
            changed.append(rid)
            covered.add(rid)
        elif rid in ft.covered and rid in want:
            covered.add(rid)
        elif rid in ft.covered and o.status == "implemented":
            o.status = "open"   # dækningen gælder ikke længere – kun krav, platformen selv har markeret
            changed.append(rid)
    ft.covered = sorted(covered)
    return changed


def status(system: AISystem) -> dict[str, Any] | None:
    """Fasttrack-status for et system (profil, stopspørgsmål, om det er henvist til fuld registrering) – None, hvis
    systemet ikke er oprettet via fasttrack.
    """
    ft = system.fasttrack
    if ft is None:
        return None
    try:
        profile = knowledge.fasttrack_profile(ft.profile)
    except KeyError:
        profile = None
    state, broken = _state(system, profile)
    overdue = bool(state == "active" and ft.recheck_due and ft.recheck_due < date.today().isoformat())
    return {
        **ft.model_dump(),
        "title": profile["title"] if profile else ft.profile,
        "state": state,
        "broken": broken,
        "recheck_overdue": overdue,
        "coverage": coverage(profile) if profile and state == "active" else [],
    }


def public_profiles() -> list[dict[str, Any]]:
    """Profiler til brugerfladen (uden interne felter)."""
    return [
        {
            "id": p["id"], "title": p["title"], "summary": p["summary"], "recheck_months": p["recheck_months"],
            "ask": p["ask"], "checks": p["checks"], "platform_answers": p["platform_answers"],
            "pass_answers": p["pass_answers"], "answer_notes": p.get("answer_notes") or {},
            "coverage": coverage(p),
        }
        for p in knowledge.fasttrack_profiles()
    ]
