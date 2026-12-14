"""Synkronisering til målsystemer: dry-run som standard, idempotent via payload-hash, audit-logget."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .connectors.base import Connector, ConnectorError
from .connectors.registry import get_connector
from . import lifecycle
from .intake.engine import open_questions
from .mapping import build_payload, payload_hash
from .store import Store


@dataclass
class SyncResult:
    """Resultatet af én synkronisering: handlingen, målsystemets id, det (planlagte) indhold og en besked til brugeren."""
    target: str
    action: str  # dry_run | skipped_unchanged | created | updated | failed
    external_id: str | None
    payload: dict[str, Any]
    message: str = ""


def sync(store: Store, system_id: str, target: str, apply: bool = False, actor: str = "system",
         connector: Connector | None = None) -> SyncResult:
    """Synkronisér et system til et målsystem.

    Uden `apply` er det et dry-run, der kun viser indholdet. Med `apply` sendes intet, hvis systemet er arkiveret,
    registreringen ikke er færdig eller bekræftet, svarene er modstridende, eller vurderingen er forældet – et
    ufærdigt billede må ikke nå målsystemerne. Uændret indhold (samme hash) sendes ikke igen. Fejl hos målsystemet
    logges i revisionssporet; en gennemført sync gemmer målsystemets id og logges som `sync.<target>`.
    """
    system = store.get(system_id)
    payload = build_payload(system, target)
    digest = payload_hash(payload)
    state = store.get_sync(system_id, target)
    ext = state["external_id"] if state else None

    if system.archived:
        return SyncResult(target, "failed", ext, payload, "Systemet er arkiveret – gendan det før synkronisering")

    if not apply:
        return SyncResult(target, "dry_run", ext, payload, "Ingen ændringer skrevet (brug --apply)")
    pending = not_ready(system)
    if pending:
        # specs/009: et ufærdigt eller ubekræftet billede må ikke nå målsystemerne
        return SyncResult(target, "failed", ext, payload,
                          f"Registreringen er ikke færdig – {len(pending)} påkrævede svar mangler eller er ubekræftede "
                          f"({', '.join(pending[:5])}{' …' if len(pending) > 5 else ''})")
    if system.classification and system.classification.status == "inconsistent":
        # specs/011 FR-8: modstridende svar må ikke nå målsystemerne
        msgs = [i.message for i in system.classification.issues if i.kind == "inconsistency"]
        return SyncResult(target, "failed", ext, payload, "Svarene er modstridende – ret dem før synkronisering: " + " ".join(msgs))
    current = lifecycle.assessment(system)
    if not current["current"]:
        # specs/012 FR-2: et forældet billede må ikke nå målsystemerne
        return SyncResult(target, "failed", ext, payload, "Vurderingen er forældet – genberegn før synkronisering: "
                          + " ".join(current["reasons"]))
    if state and state["payload_hash"] == digest:
        return SyncResult(target, "skipped_unchanged", ext, payload, "Payload uændret siden sidste sync")

    conn = connector or get_connector(target)
    try:
        new_id = conn.upsert(payload, None if (ext or "").startswith("file:") else ext)
    except ConnectorError as exc:
        store.log(system_id, actor, f"sync.{target}.failed", {"error": str(exc)})
        return SyncResult(target, "failed", ext, payload, str(exc))

    with store.lock:
        store.set_sync(system_id, target, new_id, digest)
        system = store.get(system_id)
        system.external_refs[target] = new_id
        store.save(system, actor, f"sync.{target}", {"external_id": new_id, "payload_hash": digest})
    return SyncResult(target, "updated" if ext else "created", new_id, payload)


def not_ready(system) -> list[str]:
    """Påkrævede spørgsmål, der mangler svar, eller hvor svaret ikke er bekræftet af et menneske."""
    return [q.id for q in open_questions(system, include_unconfirmed=True) if q.required]
