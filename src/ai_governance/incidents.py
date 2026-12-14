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


CONDITION_LABEL = {
    "death": "Ved dødsfald",
    "widespread_or_critical_infrastructure": "Ved udbredt overtrædelse eller alvorlig forstyrrelse af kritisk infrastruktur",
    "provider_unreachable": "Hvis udbyderen ikke kan kontaktes",
    "risk_art79": "Hvis systemet udgør en risiko efter art. 79(1)",
    "gdpr_high_risk": "Ved sandsynligvis høj risiko for de registrerede",
}


def deadline_text(d: dict[str, Any]) -> str:
    """Fristen i læsbar form ("senest 24 timer", "straks")."""
    if "deadline_hours" in d:
        return f"senest {d['deadline_hours']} timer"
    if "deadline_days" in d:
        return "straks" if d["deadline_days"] == 0 else f"senest {d['deadline_days']} dage"
    return ""


def overview(classification: Classification | None) -> dict[str, Any] | None:
    """Alle pligter ved en hændelse for systemet – også de betingede – til visning og dossier (specs/014 FR-6)."""
    if classification is None:
        return None
    data = knowledge.incident_rules()
    rule_id = classification.facts.get("ai_act.incident_rule", "dora_only")
    rule = data["rules"][rule_id]

    def row(d: dict[str, Any], track: str) -> dict[str, Any]:
        """Én hændelsespligt som række til visning."""
        return {"id": d["id"], "track": track, "text": d["text"], "reference": d.get("reference", ""),
                "deadline": deadline_text(d), "condition": CONDITION_LABEL.get(d.get("when", ""), "")}

    tracks = [{"id": "ai_act", "label": rule["label"], "reference": rule["reference"],
               "duties": [row(d, "ai_act") for d in rule["duties"]]},
              {"id": "dora", "label": "IKT-hændelse (DORA)", "reference": data["dora"]["reference"],
               "duties": [row({"id": "dora_classify", "text": data["dora"]["text"], "reference": data["dora"]["reference"]},
                              "dora")]}]
    if classification.facts.get("gdpr.personal_data") is True:
        g = data["gdpr_breach"]
        tracks.append({"id": "gdpr", "label": g["label"], "reference": g["reference"],
                       "duties": [row(d, "gdpr") for d in g["duties"]]})
    return {"rule": rule_id, "tracks": [t for t in tracks if t["duties"]]}
