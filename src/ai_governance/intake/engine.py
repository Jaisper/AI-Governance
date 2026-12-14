"""Spørgeskemamotor: hvilke spørgsmål er relevante nu, og validering af svar."""
from __future__ import annotations

from typing import Any

from .. import knowledge
from ..conditions import evaluate
from ..models import AISystem, Question

TRUE_WORDS = {"ja", "j", "yes", "y", "true", "1", "sand"}
FALSE_WORDS = {"nej", "n", "no", "false", "0", "falsk"}


class ValidationError(ValueError):
    """Et svar passer ikke til spørgsmålets type eller svarmuligheder."""
    pass


def applicable_questions(system: AISystem) -> list[Question]:
    """De spørgsmål, der er relevante for systemet ud fra de svar, der allerede er givet (`when`-betingelser)."""
    values = system.answer_values()
    return [q for q in knowledge.questionnaire().questions if evaluate(q.when, values)]


def open_questions(system: AISystem, include_unconfirmed: bool = True) -> list[Question]:
    """Relevante spørgsmål, der mangler svar (eller hvor et hentet svar ikke er bekræftet)."""
    out = []
    for q in applicable_questions(system):
        a = system.answers.get(q.id)
        if a is None or (include_unconfirmed and not a.confirmed):
            out.append(q)
    return out


def missing_required(system: AISystem) -> list[Question]:
    """Relevante, påkrævede spørgsmål uden et bekræftet svar."""
    return [q for q in open_questions(system, include_unconfirmed=False) if q.required]


def stale_answers(system: AISystem) -> list[str]:
    """Svar på spørgsmål, der ikke længere er relevante (fx efter ændret anskaffelsesform)."""
    relevant = {q.id for q in applicable_questions(system)}
    return [k for k in system.answers if k not in relevant]


def normalise(question: Question, value: Any) -> Any:
    """Valider og normalisér et svar til spørgsmålets type."""
    t = question.type
    if t in ("text", "longtext"):
        if value is None or str(value).strip() == "":
            raise ValidationError(f"{question.id}: tomt svar")
        return str(value).strip()
    if t == "bool":
        if isinstance(value, bool):
            return value
        s = str(value).strip().lower()
        if s in TRUE_WORDS:
            return True
        if s in FALSE_WORDS:
            return False
        raise ValidationError(f"{question.id}: forventede ja/nej, fik {value!r}")
    opts = question.options or {}
    if t == "choice":
        v = _match_option(str(value), opts)
        if v is None:
            raise ValidationError(f"{question.id}: ugyldigt valg {value!r}. Gyldige: {list(opts)}")
        return v
    if t == "multichoice":
        raw = value if isinstance(value, (list, tuple)) else [p for p in str(value).split(",")]
        result = []
        for item in raw:
            v = _match_option(str(item).strip(), opts)
            if v is None:
                raise ValidationError(f"{question.id}: ugyldigt valg {item!r}. Gyldige: {list(opts)}")
            if v not in result:
                result.append(v)
        if not result:
            raise ValidationError(f"{question.id}: mindst ét valg kræves")
        if "none" in result and len(result) > 1:
            raise ValidationError(f"{question.id}: 'none' kan ikke kombineres med andre valg")
        return result
    raise ValidationError(f"Ukendt spørgsmålstype {t}")


def _match_option(value: str, opts: dict[str, str]) -> str | None:
    if value in opts:
        return value
    low = value.lower()
    for key, label in opts.items():
        if low == key.lower() or low == label.lower():
            return key
    if value.isdigit():  # 1-baseret nummer i listen
        idx = int(value) - 1
        keys = list(opts)
        if 0 <= idx < len(keys):
            return keys[idx]
    return None
