"""Driftslog (specs/028): strukturerede JSON-linjer om forespørgsler, afvisninger og fejl – uden personoplysninger.

Revisionssporet (`store.py`) logger ændringer i governance-data og udtræk af data. Driftsloggen logger, hvordan
appen kører, og er beregnet til virksomhedens SIEM (kap. 08 §8). Den indeholder aldrig brugeridentitet,
forespørgslens indhold, query-parametre eller fejlbeskeder – kun ruteskabelon, status, varighed, fejltype og et
forespørgsels-id, som også sendes i svaret (`X-Request-ID`), så en linje kan kobles til SSO-proxyens adgangslog.

Niveau sættes med `AIGOV_LOG_LEVEL` (standard INFO). Linjerne skrives til stderr.
"""
from __future__ import annotations

import json
import logging
import os
import sys
from datetime import datetime, timezone
from typing import IO, Any

LOGGER_NAME = "ai_governance"
log = logging.getLogger(LOGGER_NAME)


class JsonFormatter(logging.Formatter):
    """Én JSON-linje pr. hændelse: tidspunkt (UTC), niveau, hændelse og hændelsens felter."""

    def format(self, record: logging.LogRecord) -> str:
        out: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "event": record.getMessage(),
        }
        out.update(getattr(record, "fields", None) or {})
        return json.dumps(out, ensure_ascii=False, sort_keys=True, default=str)


def configure(stream: IO[str] | None = None) -> None:
    """Send driftsloggen som JSON-linjer til `stream` (standard stderr). Kan kaldes igen, fx i tests."""
    handler = logging.StreamHandler(stream or sys.stderr)
    handler.setFormatter(JsonFormatter())
    log.handlers[:] = [handler]
    log.setLevel(os.environ.get("AIGOV_LOG_LEVEL", "INFO").upper())
    log.propagate = False


def event(name: str, level: int = logging.INFO, **fields: Any) -> None:
    """Skriv hændelsen `name` med felterne `fields`. Felterne må ikke indeholde personoplysninger."""
    log.log(level, name, extra={"fields": fields})


def level_for(status: int) -> int:
    """Niveau efter HTTP-status: fejl i appen er ERROR, afviste kald WARNING, resten INFO."""
    return logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
