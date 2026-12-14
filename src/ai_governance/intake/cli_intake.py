"""Regelbaseret intake uden LLM (FR-015)."""
from __future__ import annotations

from typing import Callable

from .. import knowledge
from ..connectors.base import ConnectorError
from ..connectors.registry import get_connector
from ..service import GovernanceService
from .engine import open_questions


def _ask(q, current, read: Callable[[str], str], write: Callable[[str], None]) -> str | None:
    write(f"\n[{q.section}] {q.text}" + (" *" if q.required else ""))
    if q.help:
        write(f"  ℹ {q.help}")
    if q.why:
        write(f"  Hvorfor: {q.why}" + (f" ({q.reference})" if q.reference else ""))
    if q.options:
        for i, (k, label) in enumerate(q.options.items(), 1):
            extra = (q.option_help or {}).get(k)
            write(f"  {i}. {label}  ({k})" + (f" – {extra}" if extra else ""))
        if q.type == "multichoice":
            write("  Flere valg adskilles med komma.")
    elif q.type == "bool":
        write("  ja/nej")
    if current is not None:
        write(f"  Forudfyldt: {current} – tryk Enter for at bekræfte, eller skriv nyt svar.")
    raw = read("> ").strip()
    if raw == "" and current is not None:
        return "__confirm__"
    if raw == "" and not q.required:
        return None
    return raw


def run_intake(service: GovernanceService, system_id: str, prefill: bool = False,
               read: Callable[[str], str] = input, write: Callable[[str], None] = print) -> None:
    """`aigov intake`: regelbaseret registrering i terminalen uden AI, afsnit for afsnit."""
    if prefill:
        _try_prefill(service, system_id, read, write)
    skipped: set[str] = set()
    sections = {s.id: s.title for s in knowledge.questionnaire().sections}
    last_section = None
    while True:
        system = service.store.get(system_id)
        pending = [q for q in open_questions(system) if q.id not in skipped]
        if not pending:
            break
        q = pending[0]
        if q.section != last_section:
            write(f"\n=== {sections.get(q.section, q.section)} ===")
            last_section = q.section
        existing = system.answers.get(q.id)
        raw = _ask(q, existing.value if existing else None, read, write)
        if raw is None:
            skipped.add(q.id)
            continue
        if raw == "__confirm__":
            service.confirm(system_id, [q.id])
            continue
        _, errors = service.record_answers(system_id, {q.id: raw})
        for e in errors:
            write(f"  ✗ {e}")
    system = service.store.get(system_id)
    c = system.classification
    write("\nIntake gennemført.")
    if c:
        write(f"Risikoklasse: {c.facts.get('ai_act.risk_class')} | Governance-niveau: {c.governance_tier} | Krav: {len(system.obligations)}")
        for p in c.open_points:
            write(f"  ! {p}")


def _try_prefill(service: GovernanceService, system_id: str, read, write) -> None:
    name = read("Systemnavn til opslag i ServiceNow (Enter for at springe over): ").strip()
    if not name:
        return
    try:
        conn = get_connector("servicenow")
        hits = conn.lookup(name)
    except ConnectorError as exc:
        write(f"  ServiceNow ikke tilgængelig: {exc}")
        return
    if not hits:
        write("  Ingen match i ServiceNow.")
        return
    for i, h in enumerate(hits, 1):
        write(f"  {i}. {h.get('name')} ({h.get('ref')})")
    pick = read("Vælg nummer (Enter = ingen): ").strip()
    if pick.isdigit() and 1 <= int(pick) <= len(hits):
        values = conn.prefill(hits[int(pick) - 1]["ref"])
        service.record_answers(system_id, values, source="servicenow", confirmed=False)
        write(f"  Forudfyldt {len(values)} felter – du bliver bedt om at bekræfte dem.")
