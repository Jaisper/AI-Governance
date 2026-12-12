"""Fasttrack for lavrisiko-agenter bygget af medarbejdere (specs/010-fasttrack).

Fasttracket forkorter kun registreringen: det afgør, hvilke svar der skrives. Klassifikationen sker
bagefter med de samme regler som for alle andre systemer.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from . import knowledge
from .models import AISystem

CHECK_VALUES = ("yes", "no", "unknown")


class FastTrackError(ValueError):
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


def status(system: AISystem) -> dict[str, Any] | None:
    ft = system.fasttrack
    if ft is None:
        return None
    try:
        profile = knowledge.fasttrack_profile(ft.profile)
    except KeyError:
        profile = None
    broken = broken_answers(system, profile) if profile and ft.outcome == "passed" else []
    state = "referred" if ft.outcome == "referred" else "lapsed" if broken else "active"
    overdue = bool(state == "active" and ft.recheck_due and ft.recheck_due < date.today().isoformat())
    return {
        **ft.model_dump(),
        "title": profile["title"] if profile else ft.profile,
        "state": state,
        "broken": broken,
        "recheck_overdue": overdue,
    }


def public_profiles() -> list[dict[str, Any]]:
    """Profiler til brugerfladen (uden interne felter)."""
    return [
        {
            "id": p["id"], "title": p["title"], "summary": p["summary"], "recheck_months": p["recheck_months"],
            "ask": p["ask"], "checks": p["checks"], "platform_answers": p["platform_answers"],
            "shared_dpia": (p.get("shared_dpia") or {}).get("reference"),
        }
        for p in knowledge.fasttrack_profiles()
    ]
