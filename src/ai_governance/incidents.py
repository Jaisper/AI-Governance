"""Pligter ved en alvorlig hændelse (specs/011 FR-5). Reglerne ligger i knowledge/rules/incidents.yaml."""
from __future__ import annotations

from typing import Any

from . import knowledge
from .models import Classification


def duties(classification: Classification, serious: bool = True, death: bool = False,
           widespread_or_critical_infrastructure: bool = False, provider_unreachable: bool = False,
           risk_art79: bool = False, gdpr_high_risk: bool = False) -> dict[str, Any]:
    """Rollebestemte pligter for en registreret hændelse. Altid DORA-klassifikation – og GDPR art. 33-34 som
    parallelt spor, når systemet behandler personoplysninger (specs/013 FR-2)."""
    data = knowledge.incident_rules()
    rule_id = classification.facts.get("ai_act.incident_rule", "dora_only") if serious else "dora_only"
    rule = data["rules"][rule_id]
    flags = {"death": death, "widespread_or_critical_infrastructure": widespread_or_critical_infrastructure,
             "provider_unreachable": provider_unreachable, "risk_art79": risk_art79, "gdpr_high_risk": gdpr_high_risk}
    out = [d for d in rule["duties"] if not d.get("when") or flags.get(d["when"])]
    out.append({"id": "dora_classify", "text": data["dora"]["text"], "reference": data["dora"]["reference"]})
    gdpr = classification.facts.get("gdpr.personal_data") is True
    if gdpr:
        out += [d for d in data["gdpr_breach"]["duties"] if not d.get("when") or flags.get(d["when"])]
    return {"rule": rule_id, "label": rule["label"], "reference": rule["reference"], "duties": out, "gdpr_breach": gdpr}
