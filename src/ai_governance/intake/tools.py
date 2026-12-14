"""Agent-værktøjer (contracts/agent-tools.md). Uafhængige af LLM-klienten, så de kan testes direkte."""
from __future__ import annotations

import json
from typing import Any, Callable

from ..connectors.base import ConnectorError
from ..connectors.registry import get_connector
from ..models import AISystem
from ..service import GovernanceService
from .engine import open_questions

SYSTEMS = ["servicenow", "aris", "decision_focus"]


def _obj(props: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "get_open_questions",
        "description": "Hent de relevante spørgsmål, der endnu mangler svar eller bekræftelse, i spørgeskemaets rækkefølge. Kald dette før du stiller spørgsmål til brugeren.",
        "input_schema": _obj({"limit": {"type": "integer", "description": "Maks antal spørgsmål (standard 5)"}}, []),
    },
    {
        "name": "record_answers",
        "description": "Registrér svar på spørgsmål. Sæt user_stated=true kun når brugeren selv har givet værdien; sæt false når du har udledt den – så registreres den som ubekræftet. Brug spørgsmålets option-nøgler for choice/multichoice og true/false for bool.",
        "input_schema": _obj({
            "answers": {"type": "array", "items": _obj({
                "question_id": {"type": "string"},
                "value": {"description": "Tekst, bool, option-nøgle eller liste af option-nøgler",
                          "anyOf": [{"type": "string"}, {"type": "boolean"}, {"type": "array", "items": {"type": "string"}}]},
                "user_stated": {"type": "boolean"},
            }, ["question_id", "value", "user_stated"])},
        }, ["answers"]),
    },
    {
        "name": "lookup_external",
        "description": "Søg efter systemet i ServiceNow (CMDB), ARIS (processer) eller Decision Focus (aktiver), så kendte oplysninger kan genbruges.",
        "input_schema": _obj({"system": {"type": "string", "enum": SYSTEMS}, "query": {"type": "string"}}, ["system", "query"]),
    },
    {
        "name": "prefill_from_external",
        "description": "Hent felter fra en fundet post i et eksternt system og registrér dem som ubekræftede svar.",
        "input_schema": _obj({"system": {"type": "string", "enum": SYSTEMS}, "ref": {"type": "string"}}, ["system", "ref"]),
    },
    {
        "name": "get_classification",
        "description": "Hent den aktuelle deterministiske klassifikation (AI Act, DORA, GDPR), begrundelser, åbne punkter og gældende krav. Du må forklare den, men ikke ændre den.",
        "input_schema": _obj({}, []),
    },
]
for _t in TOOL_DEFINITIONS:
    _t["strict"] = True


def _question_view(q) -> dict[str, Any]:
    return {k: v for k, v in {
        "id": q.id, "section": q.section, "text": q.text, "type": q.type, "required": q.required,
        "help": q.help, "why": q.why, "reference": q.reference, "options": q.options, "option_help": q.option_help, "prefill_source": q.prefill.system if q.prefill else None,
    }.items() if v is not None}


def classification_summary(system: AISystem) -> dict[str, Any]:
    """Kort udgave af klassifikationen, som assistenten får at se efter hvert værktøjskald."""
    c = system.classification
    if not c:
        return {"status": "ingen klassifikation endnu"}
    return {
        "risk_class": c.facts.get("ai_act.risk_class"),
        "role": c.facts.get("ai_act.role"),
        "dora_critical_function": c.facts.get("dora.supports_cif"),
        "dpia_required": c.facts.get("gdpr.dpia_required"),
        "dpia_status": c.facts.get("gdpr.dpia_status"),
        "classification_status": c.status,
        "issues": [i.model_dump() for i in c.issues],
        "governance_tier": c.governance_tier,
        "open_points": c.open_points,
        "obligations": len(system.obligations),
    }


class AgentToolbox:
    """Værktøjerne, Claude-assistenten må bruge under registreringen af ét system.

    Hvert værktøj er en metode `_t_<navn>` og kalder `GovernanceService`, så samme validering og revisionsspor gælder
    som for brugerfladen; hvert kald logges som `agent.tool.<navn>`. Assistenten kan registrere og forudfylde svar,
    men ikke bekræfte dem eller træffe beslutninger (specs/018 FR-2).
    """
    def __init__(self, service: GovernanceService, system_id: str, connector_factory: Callable = get_connector):
        self.svc = service
        self.system_id = system_id
        self.connector_factory = connector_factory

    def execute(self, name: str, args: dict[str, Any]) -> tuple[str, bool]:
        """Kør et værktøj. Returnerer (JSON-resultat, is_error)."""
        handler = getattr(self, f"_t_{name}", None)
        if handler is None:
            return json.dumps({"error": f"Ukendt værktøj {name}"}), True
        try:
            result = handler(**args)
            self.svc.store.log(self.system_id, self.svc.actor, f"agent.tool.{name}", {"args": args})
            return json.dumps(result, ensure_ascii=False, default=str), False
        except (ConnectorError, KeyError, ValueError, TypeError) as exc:
            return json.dumps({"error": str(exc)}, ensure_ascii=False), True

    def _t_get_open_questions(self, limit: int = 5) -> dict[str, Any]:
        system = self.svc.store.get(self.system_id)
        qs = open_questions(system)
        unconfirmed = {k: a.value for k, a in system.answers.items() if not a.confirmed}
        return {"remaining": len(qs), "questions": [_question_view(q) for q in qs[: max(1, limit)]],
                "unconfirmed_answers": unconfirmed}

    def _t_record_answers(self, answers: list[dict[str, Any]]) -> dict[str, Any]:
        """Registrér svar fra samtalen.

        Kun mennesker bekræfter svar (specs/018 FR-2): svar, assistenten selv udleder, gemmes ubekræftede. Har et
        spørgsmål allerede et ubekræftet svar (forudfyldt eller udledt), kan assistenten heller ikke gøre det
        bekræftet ved at registrere det igen som "brugerens svar" – det forbliver ubekræftet, til brugeren klikker
        "Bekræft" i formularen.
        """
        current = self.svc.store.get(self.system_id).answers
        pending = {qid for qid, a in current.items() if not a.confirmed}
        stated = {a["question_id"]: a["value"] for a in answers
                  if a.get("user_stated") and a["question_id"] not in pending}
        inferred = {a["question_id"]: a["value"] for a in answers if a["question_id"] not in stated}
        errors: list[str] = []
        system = None
        if stated:
            system, e = self.svc.record_answers(self.system_id, stated, source="agent")
            errors += e
        if inferred:
            system, e = self.svc.record_answers(self.system_id, inferred, source="agent_inferred", confirmed=False)
            errors += e
        system = system or self.svc.store.get(self.system_id)
        out: dict[str, Any] = {"errors": errors, "classification": classification_summary(system)}
        if inferred:
            out["awaiting_user_confirmation"] = sorted(inferred)
            out["note"] = "Disse svar er ubekræftede. Brugeren bekræfter dem selv med 'Bekræft' i formularen."
        return out

    def _t_lookup_external(self, system: str, query: str) -> dict[str, Any]:
        return {"candidates": self.connector_factory(system).lookup(query)}

    def _t_prefill_from_external(self, system: str, ref: str) -> dict[str, Any]:
        values = self.connector_factory(system).prefill(ref)
        if not values:
            return {"prefilled": {}, "note": "Ingen felter fundet"}
        _, errors = self.svc.record_answers(self.system_id, values, source=system, confirmed=False)  # type: ignore[arg-type]
        return {"prefilled": values, "errors": errors,
                "note": "Registreret som ubekræftet. Brugeren bekræfter selv værdierne (knappen 'Bekræft' i formularen)."}

    def _t_get_classification(self) -> dict[str, Any]:
        system = self.svc.store.get(self.system_id)
        c = system.classification
        return {
            "summary": classification_summary(system),
            "rationale": [r.model_dump() for r in c.rationale] if c else [],
            "obligations": [{"id": o.requirement_id, "reference": o.reference, "title": o.title, "status": o.status} for o in system.obligations],
        }
