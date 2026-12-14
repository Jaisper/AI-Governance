"""Governance-store: system of record for AI-inventaret.

SQLite som standard (kan skiftes til virksomhedens database). Hver ændring skrives til et
append-only revisionsspor, hvor hver hændelse indeholder hash af den forrige (hash-kæde),
så efterfølgende manipulation kan opdages med `verify_audit_chain()`.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from typing import Any, Iterator

from .models import AISystem, utcnow

SCHEMA = """
CREATE TABLE IF NOT EXISTS ai_systems (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version INTEGER NOT NULL,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    system_id TEXT,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    payload TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sync_state (
    system_id TEXT NOT NULL,
    target TEXT NOT NULL,
    external_id TEXT,
    payload_hash TEXT NOT NULL,
    synced_at TEXT NOT NULL,
    PRIMARY KEY (system_id, target)
);
"""

GENESIS = "0" * 64


def default_db_path() -> Path:
    """Databasefilen: `AIGOV_DB` eller `data/ai_governance.db`."""
    return Path(os.environ.get("AIGOV_DB", "data/ai_governance.db"))


def _locked(fn):
    """Serialisér adgang: sikrer trådsikkerhed (web) og en lineær hash-kæde i revisionssporet."""
    @wraps(fn)
    def wrapper(self, *a, **kw):
        with self._lock:
            return fn(self, *a, **kw)
    return wrapper


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


class ConflictError(ValueError):
    """Systemet er gemt af en anden proces siden det blev læst."""


class Store:
    """Adgang til databasen: AI-systemer (versioneret JSON), revisionsspor (hash-kæde) og synkroniseringstilstand.

    Invarianter, som review skal holde fast i:
    - Al skrivning sker i `_tx()` (BEGIN IMMEDIATE), og hver ændring af et system skriver præcis én hændelse i
      revisionssporet i samme transaktion – ændringen og sporet kan ikke komme ud af trit.
    - `save()` afviser at overskrive en nyere version (`ConflictError`, optimistisk samtidighed).
    - Revisionssporet ændres aldrig – der findes ingen UPDATE eller DELETE på `audit_events`.
    """
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else default_db_path()
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        # Transaktioner styres eksplicit (`_tx`): BEGIN IMMEDIATE tager skrivelåsen, FØR den seneste hash læses, så
        # flere processer (server, `aigov reassess`, flere workers) ikke kan forgrene hash-kæden (specs/014 FR-3).
        self.conn = sqlite3.connect(str(self.path), check_same_thread=False, isolation_level=None, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA busy_timeout = 30000")
        self.conn.executescript(SCHEMA)

    @contextmanager
    def _tx(self):
        """Skrivetransaktion på tværs af processer: låsen tages før læsning af kædens seneste hash."""
        with self._lock:
            if self.conn.in_transaction:      # indlejret kald i samme transaktion
                yield
                return
            self.conn.execute("BEGIN IMMEDIATE")
            try:
                yield
            except BaseException:
                self.conn.execute("ROLLBACK")
                raise
            self.conn.execute("COMMIT")

    @property
    def lock(self) -> threading.RLock:
        """Lås til læs-ændr-skriv-forløb på tværs af kald (fx i service-laget)."""
        return self._lock

    # ------------------------------------------------------------------ systems
    @_locked
    def new_system(self, actor: str) -> AISystem:
        """Opret et tomt AI-system med et tilfældigt id (AIS-XXXXXXXX) og log oprettelsen."""
        system = AISystem(id=f"AIS-{uuid.uuid4().hex[:8].upper()}")
        self.save(system, actor, "system.created")
        return system

    @_locked
    def save(self, system: AISystem, actor: str, action: str, detail: dict[str, Any] | None = None) -> AISystem:
        """Gem systemet og skriv hændelsen `action` i revisionssporet – i samme transaktion.

        `system.version` skal være den version, der blev læst; ellers `ConflictError`. Versionen tælles op her.
        """
        with self._tx():
            # Optimistisk samtidighed (specs/014 FR-3): en anden proces må ikke have gemt systemet imellem
            row = self.conn.execute("SELECT version FROM ai_systems WHERE id=?", (system.id,)).fetchone()
            if row and row["version"] != system.version:
                raise ConflictError(f"{system.id} er ændret af en anden (version {row['version']}, ikke {system.version}) "
                                    "– genindlæs og prøv igen")
            system.version += 1
            system.updated_at = utcnow()
            data = system.model_dump(mode="json")
            self.conn.execute(
                "INSERT INTO ai_systems (id, name, version, data, updated_at) VALUES (?,?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET name=excluded.name, version=excluded.version, data=excluded.data, updated_at=excluded.updated_at",
                (system.id, system.name, system.version, _canonical(data), system.updated_at),
            )
            self._append_event(system.id, actor, action, {"version": system.version, **(detail or {})})
        return system

    @_locked
    def get(self, system_id: str) -> AISystem:
        """Hent et system. `KeyError`, hvis det ikke findes."""
        row = self.conn.execute("SELECT data FROM ai_systems WHERE id=?", (system_id,)).fetchone()
        if not row:
            raise KeyError(f"AI-system {system_id} findes ikke")
        return AISystem.model_validate_json(row["data"])

    @_locked
    def list(self) -> list[AISystem]:
        """Alle systemer (også arkiverede), sorteret efter navn."""
        rows = self.conn.execute("SELECT data FROM ai_systems ORDER BY name").fetchall()
        return [AISystem.model_validate_json(r["data"]) for r in rows]

    # ------------------------------------------------------------------ audit
    def _append_event(self, system_id: str | None, actor: str, action: str, payload: dict[str, Any]) -> None:
        # Kaldes KUN inde i `_tx()`: skrivelåsen er taget, før den seneste hash læses, så to processer ikke kan
        # bygge videre på samme hash. Hashen dækker tid, system, aktør, handling, indhold og forrige hash i kanonisk
        # JSON (sorterede nøgler) – samme serialisering som `verify_audit_chain` genberegner.
        last = self.conn.execute("SELECT hash FROM audit_events ORDER BY seq DESC LIMIT 1").fetchone()
        prev = last["hash"] if last else GENESIS
        ts = utcnow()
        body = _canonical({"ts": ts, "system_id": system_id, "actor": actor, "action": action, "payload": payload, "prev": prev})
        digest = hashlib.sha256(body.encode()).hexdigest()
        self.conn.execute(
            "INSERT INTO audit_events (ts, system_id, actor, action, payload, prev_hash, hash) VALUES (?,?,?,?,?,?,?)",
            (ts, system_id, actor, action, _canonical(payload), prev, digest),
        )

    @_locked
    def log(self, system_id: str | None, actor: str, action: str, payload: dict[str, Any]) -> None:
        """Skriv en hændelse i revisionssporet uden at ændre et system (fx agentens værktøjskald)."""
        with self._tx():
            self._append_event(system_id, actor, action, payload)

    def events(self, system_id: str | None = None) -> Iterator[sqlite3.Row]:
        """Revisionssporets hændelser i rækkefølge – for ét system eller alle."""
        with self._lock:
            if system_id:
                rows = self.conn.execute("SELECT * FROM audit_events WHERE system_id=? ORDER BY seq", (system_id,)).fetchall()
            else:
                rows = self.conn.execute("SELECT * FROM audit_events ORDER BY seq").fetchall()
        return iter(rows)

    @_locked
    def head(self) -> dict[str, Any]:
        """Seneste hændelse i kæden (nummer og hash) – gemmes uden for databasen som forankring (specs/018 FR-7)."""
        row = self.conn.execute("SELECT seq, hash FROM audit_events ORDER BY seq DESC LIMIT 1").fetchone()
        return {"seq": row["seq"], "hash": row["hash"]} if row else {"seq": 0, "hash": GENESIS}

    @_locked
    def verify_audit_chain(self, anchor: str | None = None) -> tuple[bool, str]:
        """Genberegn hele kæden. Med `anchor` ("SEQ:HASH", fx fra `head()`) kontrolleres desuden, at hændelse SEQ
        stadig har den forankrede hash.

        Kæden alene afslører ændringer i enkelte hændelser, men ikke en angriber med skriveadgang, der genberegner
        hele kæden. Den forankrede hash ligger uden for databasen og opdager også det.
        """
        want: tuple[int, str] | None = None
        if anchor:
            seq_s, _, hash_s = anchor.partition(":")
            if not seq_s.strip().isdigit() or len(hash_s.strip()) != 64:
                raise ValueError("Forankringen skal have formen SEQ:HASH (hændelsesnummer og 64 tegns hash)")
            want = (int(seq_s), hash_s.strip().lower())
        prev = GENESIS
        n = 0
        anchored = want is None
        for row in self.conn.execute("SELECT * FROM audit_events ORDER BY seq"):
            n += 1
            if row["prev_hash"] != prev:
                return False, f"Kæden er brudt ved hændelse {row['seq']} (prev_hash matcher ikke)"
            body = _canonical({
                "ts": row["ts"], "system_id": row["system_id"], "actor": row["actor"], "action": row["action"],
                "payload": json.loads(row["payload"]), "prev": prev,
            })
            if hashlib.sha256(body.encode()).hexdigest() != row["hash"]:
                return False, f"Hændelse {row['seq']} er ændret efter registrering"
            if want and row["seq"] == want[0]:
                if row["hash"] != want[1]:
                    return False, f"Hændelse {want[0]} svarer ikke til forankringen – kæden er omskrevet"
                anchored = True
            prev = row["hash"]
        if not anchored:
            return False, f"Hændelse {want[0]} fra forankringen findes ikke – kæden er afkortet"
        suffix = f", forankring ved hændelse {want[0]} passer" if want else ""
        return True, f"Revisionssporet er intakt ({n} hændelser{suffix})"

    # ------------------------------------------------------------------ sync state
    @_locked
    def get_sync(self, system_id: str, target: str) -> sqlite3.Row | None:
        """Seneste synkronisering af systemet til et målsystem (eller None)."""
        return self.conn.execute("SELECT * FROM sync_state WHERE system_id=? AND target=?", (system_id, target)).fetchone()

    @_locked
    def set_sync(self, system_id: str, target: str, external_id: str | None, payload_hash: str) -> None:
        """Registrér en synkronisering: målsystemets id og hash af det sendte indhold (til "ændret siden sidste sync")."""
        with self._tx():
            self.conn.execute(
                "INSERT INTO sync_state (system_id, target, external_id, payload_hash, synced_at) VALUES (?,?,?,?,?) "
                "ON CONFLICT(system_id, target) DO UPDATE SET external_id=excluded.external_id, payload_hash=excluded.payload_hash, synced_at=excluded.synced_at",
                (system_id, target, external_id, payload_hash, utcnow()),
            )
