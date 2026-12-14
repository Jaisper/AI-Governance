"""Integrationer til målsystemerne (ServiceNow, Decision Focus, ARIS): forudfyldning og synkronisering.

Hvad der må sendes, styres af knowledge/mappings/data_ownership.yaml (se `mapping.py`), ikke af integrationerne.
"""
from .registry import get_connector

__all__ = ["get_connector"]
