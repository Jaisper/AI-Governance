"""Datamodeller for vidensbase og AI-inventar."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field

QuestionType = Literal["text", "longtext", "bool", "choice", "multichoice"]
Target = Literal["servicenow", "decision_focus", "aris", "governance_store"]
Area = Literal["inventory", "ai_act", "dora", "gdpr", "sector"]
# "agent": brugerens eget svar, givet i samtalen med assistenten (specs/018 FR-2); "agent_inferred": udledt af
# assistenten og derfor ubekræftet, indtil brugeren bekræfter det.
AnswerSource = Literal["user", "agent", "agent_inferred", "servicenow", "aris", "decision_focus", "import", "fasttrack"]
# Kildetyper (specs/011 FR-12): bindende ret, tilsynsforventning eller intern politik/fortolkning.
SourceType = Literal["binding_eu", "binding_dk", "supervisory", "supervisory_by_analogy", "internal_policy",
                     "internal_interpretation"]
Verification = Literal["verified_primary", "unverified", "pending_legal_review"]
Applicability = Literal["current", "future", "not_applicable_transitional"]
ClassificationStatus = Literal["complete", "pending_answers", "inconsistent", "pending_legal_review"]


def utcnow() -> str:
    """Tidspunkt nu i UTC som ISO-tekst (sekunder) – bruges i alle tidsstempler."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Prefill(BaseModel):
    """Hvor et svar kan forudfyldes fra (målsystem og felt)."""
    system: Literal["servicenow", "aris", "decision_focus"]
    field: str


class Question(BaseModel):
    """Et spørgsmål i spørgeskemaet: type, svarmuligheder, betingelse (`when`) og hvilke områder svaret oplyser."""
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
    """Et afsnit i spørgeskemaet (fx "Basis", "Teknologi")."""
    id: str
    title: str
    description: str = ""
    informs: list[Area] = Field(default_factory=list)


class Questionnaire(BaseModel):
    """Hele spørgeskemaet (knowledge/intake/questionnaire.yaml)."""
    version: int
    sections: list[Section]
    questions: list[Question]

    def by_id(self) -> dict[str, Question]:
        """Spørgsmålene slået op på id."""
        return {q.id: q for q in self.questions}


class Requirement(BaseModel):
    """Et krav fra vidensbasen med retsgrundlag, kildetype, verifikation, anvendelsesdato og betingelse (`applies_when`)."""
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
    # Anvendelse i tid (specs/011 FR-3)
    applies_from: str | None = None          # ISO-dato; før denne dato er kravet "fremtidigt"
    applies_until: str | None = None
    transitional: str | None = None          # fx "aia_111_2" – overgangsregel, der kan fritage eksisterende systemer
    preparation: str | None = None           # forberedende kontrol, mens kravet er fremtidigt
    # Kildetype og verifikation (specs/011 FR-12)
    source_type: SourceType
    verification: Verification = "unverified"
    verified_on: str | None = None
    verification_note: str | None = None
    interpretation: str | None = None        # henvisning til spec-afsnit med fortolkningen
    scope: Literal["system", "entity"] = "system"   # "entity": opfyldes på virksomhedsniveau


class Answer(BaseModel):
    """Et svar med kilde og bekræftelse. Ubekræftede svar (forudfyldt eller udledt) tæller ikke som besvaret, før et
    menneske har bekræftet dem.
    """
    value: Any
    source: AnswerSource = "user"
    confirmed: bool = True
    note: str | None = None
    recorded_at: str = Field(default_factory=utcnow)


class Rationale(BaseModel):
    """Begrundelsen for ét faktum i klassifikationen – med retsgrundlag (`reference`, testes)."""
    fact: str
    value: Any
    reason: str
    reference: str | None = None


class Issue(BaseModel):
    """Forhold, der forhindrer en færdig vurdering (specs/011 FR-8)."""
    kind: Literal["inconsistency", "legal_review", "missing_answer"]
    id: str
    message: str
    reference: str | None = None


class Classification(BaseModel):
    """Resultatet af `classification.classify()`: fakta, begrundelser, åbne punkter, forhold (issues) og status, med
    vurderingsdato og regelversion, så resultatet kan genskabes.
    """
    facts: dict[str, Any]
    rationale: list[Rationale]
    governance_tier: int
    review_interval_months: int
    open_points: list[str] = Field(default_factory=list)
    as_of: str | None = None                 # vurderingsdato (ISO)
    rule_version: str | None = None          # hash af knowledge/ ved vurderingen
    status: ClassificationStatus = "complete"
    issues: list[Issue] = Field(default_factory=list)


class Decision(BaseModel):
    """Styret menneskelig beslutning (fx art. 6(3)-undtagelse, DPIA-vurdering). Sættes aldrig via svar."""
    kind: str
    outcome: str
    rationale: str
    reference: str = ""                      # fx EU-databasens registreringsnummer
    dpo_advice: str = ""
    dpo_name: str = ""                       # DPO'en, der har rådgivet (specs/012 FR-4)
    dpo_user: str = ""                       # DPO'ens bruger-id, når roller er konfigureret (specs/014 FR-4)
    # Begrundelse pr. opfyldt WP248-kriterium, når en formodning om DPIA fraviges (specs/013 FR-5)
    criteria_rationale: dict[str, str] = Field(default_factory=dict)
    decided_by: str
    decided_at: str = Field(default_factory=utcnow)
    basis: dict[str, Any] = Field(default_factory=dict)   # det, beslutningen bygger på – ændres det, bortfalder den
    rule_version: str | None = None


class Obligation(BaseModel):
    """Et krav, der gælder for systemet, med status og grundlag. `reconfirm` markerer, at kravets tekst er ændret,
    efter status blev sat.
    """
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
    applicability: Applicability = "current"
    applies_from: str | None = None
    preparation: str | None = None
    source_type: str | None = None
    verification: str | None = None
    scope: str = "system"
    definition_hash: str | None = None       # hash af kravets definition i vidensbasen
    status_hash: str | None = None           # definitionens hash, da status sidst blev sat
    reconfirm: bool = False                  # definitionen er ændret, siden status blev sat (specs/011 FR-3)
    evidence_ref: str | None = None          # hvor evidensen ligger (kontrol-id, sagsnummer, dokument-id) – specs/024
    status_note: str | None = None           # begrundelse/bemærkning til status (påkrævet ved Ikke relevant) – specs/024


DpiaStatus = Literal["draft", "dpo_review", "approved"]


class DpiaRisk(BaseModel):
    """Risiko for de registreredes rettigheder (art. 35(7)(c)). Skala 1-4 (intern metode, specs/011 FR-10).

    Foreslåede risici fra kataloget har ingen score – vurderingen skal foretages for den konkrete behandling."""
    id: str
    title: str
    description: str = ""
    likelihood: int | None = Field(None, ge=1, le=4)
    severity: int | None = Field(None, ge=1, le=4)
    proposed: bool = False
    typical_likelihood: int | None = None
    typical_severity: int | None = None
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
    dpo_user: str = ""                       # DPO'ens bruger-id, når roller er konfigureret (specs/014 FR-4)
    dpo_advice: str = ""
    prior_consultation: str = ""      # reference til høring af Datatilsynet (art. 36), hvis restrisikoen er høj
    residual_high_risk: bool | None = None   # den dataansvarliges vurdering (art. 36(1)) – scoren advarer kun
    residual_rationale: str = ""
    screening_at_creation: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utcnow)
    approved_by: str | None = None
    approved_at: str | None = None
    review_due: str | None = None
    approved_basis: str | None = None        # fingeraftryk af grundlaget ved godkendelsen (specs/012 FR-1)
    approved_values: dict[str, Any] | None = None  # de værdier, godkendelsen bygger på (specs/016 FR-2)
    needs_review: bool = False               # grundlaget er ændret siden godkendelsen


ArtefactStatus = Literal["draft", "review", "approved"]


class Artefact(BaseModel):
    """Udløst compliance-dokument defineret i knowledge/artefacts/ (specs/007-dokumenter)."""
    id: str
    type: str
    status: ArtefactStatus = "draft"
    sections: dict[str, str] = Field(default_factory=dict)
    reviewer: str = ""
    review_note: str = ""
    outcome: str = ""                         # struktureret konklusion (specs/016 FR-3)
    trigger_at_creation: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utcnow)
    approved_by: str | None = None
    approved_at: str | None = None
    review_due: str | None = None
    approved_basis: str | None = None        # fingeraftryk af grundlaget ved godkendelsen (specs/012 FR-1)
    approved_values: dict[str, Any] | None = None  # de værdier, godkendelsen bygger på (specs/016 FR-2)
    needs_review: bool = False               # grundlaget er ændret siden godkendelsen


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
    """Et AI-system i inventaret – det, der gemmes (som JSON) i `Store`. `version` bruges til optimistisk samtidighed."""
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
    decisions: dict[str, Decision] = Field(default_factory=dict)
    created_at: str = Field(default_factory=utcnow)
    updated_at: str = Field(default_factory=utcnow)

    @property
    def name(self) -> str:
        """Systemets navn (svaret på `system_name`) eller "(unavngivet)"."""
        a = self.answers.get("system_name")
        return str(a.value) if a else "(unavngivet)"

    def answer_values(self) -> dict[str, Any]:
        """Svarværdierne uden kilde og bekræftelse – input til regler og betingelser."""
        return {k: a.value for k, a in self.answers.items()}
