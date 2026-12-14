"""Opslag af integrationen for et målsystem."""
from __future__ import annotations

from .base import Connector


def get_connector(name: str) -> Connector:
    """Integrationen for et målsystem. Modulerne importeres dovent, så valgfri afhængigheder kun kræves ved brug."""
    if name == "servicenow":
        from .servicenow import ServiceNowConnector
        return ServiceNowConnector()
    if name == "decision_focus":
        from .decision_focus import DecisionFocusConnector
        return DecisionFocusConnector()
    if name == "aris":
        from .aris import ArisConnector
        return ArisConnector()
    raise ValueError(f"Ukendt system: {name}")
