"""Indstillinger: config/settings.yaml (eller AIGOV_SETTINGS) med fallback til eksempel-filen."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]


@lru_cache
def settings() -> dict[str, Any]:
    """Indstillinger fra `AIGOV_SETTINGS`, config/settings.yaml eller eksempelfilen – den første, der findes."""
    candidates = [os.environ.get("AIGOV_SETTINGS"), ROOT / "config" / "settings.yaml", ROOT / "config" / "settings.example.yaml"]
    for c in candidates:
        if c and Path(c).exists():
            with open(c, encoding="utf-8") as fh:
                return yaml.safe_load(fh) or {}
    return {}


def section(name: str) -> dict[str, Any]:
    """Ét afsnit af indstillingerne (tom dict, hvis det mangler)."""
    return dict(settings().get(name) or {})


def env(cfg: dict[str, Any], key: str) -> str | None:
    """Læs værdien af den miljøvariabel, som cfg[key] peger på."""
    var = cfg.get(key)
    return os.environ.get(var) if var else None
