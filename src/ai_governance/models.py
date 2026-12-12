"""Datamodeller for vidensbase og AI-inventar."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field

QuestionType = Literal["text", "longtext", "bool", "choice", "multichoice"]
Target = Literal["servicenow", "decision_focus", "aris", "governance_store"]
Area = Literal["inventory", "ai_act", "dora", "gdpr", "sector"]
AnswerSource = Literal["user", "agent_inferred", "servicenow", "aris", "decision_focus", "import", "fasttrack"]


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Prefill(BaseModel):
    system: Literal["servicenow", "aris", "decision_focus"]
    field: str


class Question(BaseModel):
    id: str
    section: str
    text: str
    type: QuestionType
    required: bool = False
    help: str | None = None            # hvordan man svarer (eksempler)
    why: str | None = None             # hvorfor vi spørger – konsekvens for vurderingen
    reference: str | None = None       # hjemmel
    guide: str | None = None           # "afsnit/underafsnit" i brugervejledningen (docs/guide)
    options: dict[str, str] | None = None
    option_help: dict[str, str] | None = None
    when: dict[str, Any] | None = None
    prefill: Prefill | None = None
    sync_to: list[Target] = Field(default_factory=list)
    informs: list[Area] = Field(default_factory=list)


class Section(BaseModel):
    id: str
    title: str
    description: str = ""
    informs: list[Area] = Field(default_factory=list)


class Questionnaire(BaseModel):
    version: int
    sections: list[Section]
    questions: list[Question]

    def by_id(self) -> dict[str, Question]:
        return {q.id: q for q in self.questions}


class Requirement(BaseModel):
    id: str
    regulation: str = ""
    reference: str
    title: str
    summary: str
    applies_when: dict[str, Any]
    control: str
    evidence: list[str] = Field(default_factory=list)
    system_of_record: Target
    operational_system: Target | None = None
    severity: Literal["critical", "high", "normal"] = "normal"
    effective: str | None = None


class Answer(BaseModel):
    value: Any
    source: AnswerSource = "user"
    confirmed: bool = True
    note: str | None = None
    recorded_at: str = Field(default_factory=utcnow)


class Rationale(BaseModel):
    fact: str
    value: Any
    reason: str
    reference: str | None = None


class Classification(BaseModel):
    facts: dict[str, Any]
    rationale: list[Rationale]
    governance_tier: int
    review_interval_months: int
    open_points: list[str] = Field(default_factory=list)


class Obligation(BaseModel):
    requirement_id: str
    regulation: str
    reference: str
    title: str
    control: str
    evidence: list[str]
    system_of_record: Target
    operational_system: Target | None = None
    severity: str = "normal"
    status: Literal["open", "in_progress", "implemented", "not_applicable"] = "open"


DpiaStatus = Literal["draft", "dpo_review", "approved"]


class DpiaRisk(BaseModel):
    """Risiko for de registreredes rettigheder (art. 35(7)(c)). Skala 1-4."""
    id: str
    title: str
    description: str = ""
    likelihood: int = Field(2, ge=1, le=4)
    severity: int = Field(2, ge=1, le=4)
    measures: str = ""
    residual_likelihood: int | None = Field(None, ge=1, le=4)
    residual_severity: int | None = Field(None, ge=1, le=4)


class Dpia(BaseModel):
    """Konsekvensanalyse efter GDPR art. 35 (specs/006-dpia)."""
    id: str
    status: DpiaStatus = "draft"
    sections: dict[str, str] = Field(default_factory=dict)
    risks: list[DpiaRisk] = Field(default_factory=list)
    dpo_name: str = ""
    dpo_advice: str = ""
    prior_consultation: str = ""      # reference til høring af Datatilsynet (art. 36), hvis restrisikoen er høj
    screening_at_creation: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utcnow)
    approved_by: str | None = None
    approved_at: str | None = None
    review_due: str | None = None


ArtefactStatus = Literal["draft", "review", "approved"]


class Artefact(BaseModel):
    """Udløst compliance-dokument defineret i knowledge/artefacts/ (specs/007-dokumenter)."""
    id: str
    type: str
    status: ArtefactStatus = "draft"
    sections: dict[str, str] = Field(default_factory=dict)
    reviewer: str = ""
    review_note: str = ""
    trigger_at_creation: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utcnow)
    approved_by: str | None = None
    approved_at: str | None = None
    review_due: str | None = None


class Archival(BaseModel):
    """Arkivering i stedet for sletning – data og revisionsspor bevares (specs/005-arkivering)."""
    reason: str
    by: str
    at: str = Field(default_factory=utcnow)
    external_refs: dict[str, str] = Field(default_factory=dict)


class FastTrack(BaseModel):
    """Registrering via fasttrack (specs/010-fasttrack)."""
    profile: str
    outcome: Literal["passed", "referred"]
    checks: dict[str, Literal["yes", "no", "unknown"]]
    reasons: list[str] = Field(default_factory=list)
    at: str = Field(default_factory=utcnow)
    by: str = ""
    recheck_due: str | None = None
    covered: list[str] = Field(default_factory=list)   # krav, som platformsdækningen har markeret som implementeret


class AISystem(BaseModel):
    id: str
    version: int = 0
    answers: dict[str, Answer] = Field(default_factory=dict)
    classification: Classification | None = None
    obligations: list[Obligation] = Field(default_factory=list)
    external_refs: dict[str, str] = Field(default_factory=dict)
    archived: Archival | None = None
    dpia: Dpia | None = None
    artefacts: dict[str, Artefact] = Field(default_factory=dict)
    fasttrack: FastTrack | None = None
    created_at: str = Field(default_factory=utcnow)
    updated_at: str = Field(default_factory=utcnow)

    @property
    def name(self) -> str:
        a = self.answers.get("system_name")
        return str(a.value) if a else "(unavngivet)"

    def answer_values(self) -> dict[str, Any]:
        return {k: a.value for k, a in self.answers.items()}
