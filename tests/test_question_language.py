"""Spørgsmålene stilles til forretningsfolk (specs/022): ingen lovhenvisninger eller fagudtryk i selve spørgsmålet.
Lovgrundlaget står i `reference` og »Hvorfor spørger vi?«, og fagudtryk forklares i hjælpeteksten."""
import re

from ai_governance import knowledge

# Lovhenvisninger og fagudtryk, der ikke hører hjemme i spørgsmålsteksten
JARGON = re.compile(
    r"\bart\.|§|\bAI Act\b|AI-forordning|\bGDPR\b|\bDORA\b|Solvens II|\bCI\b|CMDB|sys_id|\bIBIP\b|\bGPAI\b|general-purpose"
    r"|registrerede|fysiske personer|retsvirkning|syntetisk|tredjeland|bringe i omsætning|bragt i omsætning",
    re.IGNORECASE)
MAX_LEN = 150


def _questions():
    return knowledge.questionnaire().questions


def test_question_texts_have_no_legal_references_or_jargon():
    bad = {q.id: q.text for q in _questions() if JARGON.search(q.text)}
    assert not bad, f"Skriv spørgsmålet i hverdagssprog, og flyt henvisningen til help/why/reference: {bad}"


def test_question_texts_are_short():
    long = {q.id: len(q.text) for q in _questions() if len(q.text) > MAX_LEN}
    assert not long, f"Spørgsmål over {MAX_LEN} tegn – flyt forklaringen til hjælpeteksten: {long}"


def test_every_question_keeps_its_legal_basis_outside_the_text():
    """Lovgrundlaget forsvinder ikke, fordi det er taget ud af spørgsmålet."""
    missing = [q.id for q in _questions() if not (q.reference or q.why)]
    assert not missing


def test_section_descriptions_are_plain_language():
    """Beskrivelsen øverst i hvert trin læses også af forretningen."""
    bad = {s.id: s.description for s in knowledge.questionnaire().sections if JARGON.search(s.description)}
    assert not bad
