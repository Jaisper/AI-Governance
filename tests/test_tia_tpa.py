"""specs/015: TIA (tredjelandsoverførsel) og TPA (leverandørvurdering) – kun når de er relevante."""
import pytest

from ai_governance import artefacts as A
from ai_governance.classification import classify
from ai_governance.intake.engine import applicable_questions

from test_artefacts import approve


@pytest.fixture
def chat(load_example):
    return load_example("pensionsraadgiver-chat.yaml")


@pytest.fixture
def internal(load_example):
    return load_example("levetidsmodel.yaml")


def _docs(system):
    return {t["id"] for t in A.triggered_types(system)}


def _ob(system):
    return {o.requirement_id for o in system.obligations}


# ---------------------------------------------------------------- relevans
def test_internal_system_without_vendor_needs_neither(make_system, internal):
    s = make_system(internal)
    f = s.classification.facts
    assert f["dora.third_party"] is False and f["gdpr.third_country_transfer"] is False and f["gdpr.tia_required"] is False
    assert not {"tia", "tpa"} & _docs(s)
    assert not {"GDPR-TIA", "GDPR-ART44-46", "DORA-ART28-4"} & _ob(s)
    assert not {"third_country_access", "transfer_mechanism"} & {q.id for q in applicable_questions(s)}


def test_vendor_in_eu_without_third_country_access_needs_only_tpa(make_system, chat):
    s = make_system(chat)
    assert "third_country_access" in {q.id for q in applicable_questions(s)}
    assert "tpa" in _docs(s) and "tia" not in _docs(s)
    assert "DORA-ART28-4" in _ob(s) and not {"GDPR-TIA", "GDPR-ART44-46"} & _ob(s)


@pytest.mark.parametrize("mechanism,tia", [("scc", True), ("bcr", True), ("unknown", True), (None, True),
                                           ("adequacy", False), ("derogation", False)])
def test_tia_only_without_adequacy(chat, mechanism, tia):
    answers = chat | {"third_country_access": "yes"} | ({"transfer_mechanism": mechanism} if mechanism else {})
    c = classify(answers)
    assert c.facts["gdpr.third_country_transfer"] is True
    assert c.facts["gdpr.tia_required"] is tia


def test_derogation_goes_to_legal(chat):
    c = classify(chat | {"third_country_access": "yes", "transfer_mechanism": "derogation"})
    assert any(i.id == "art49_gdpr_derogation" and i.kind == "legal_review" for i in c.issues)


def test_unknown_access_assumes_transfer_with_open_point(chat):
    c = classify(chat | {"third_country_access": "unknown", "transfer_mechanism": "scc"})
    assert c.facts["gdpr.tia_required"] is True
    assert any("lande uden for EU/EØS" in p for p in c.open_points)
    assert any(i.id == "third_country_access_unclear" for i in c.issues)


def test_non_eu_cloud_asks_mechanism_directly(make_system, chat):
    answers = chat | {"hosting": "non_eu_cloud"}
    answers.pop("third_country_access")
    qs = {q.id for q in applicable_questions(make_system(answers))}
    assert "transfer_mechanism" in qs and "third_country_access" not in qs
    assert classify(answers).facts["gdpr.tia_required"] is True


def test_no_personal_data_no_transfer(chat):
    c = classify(chat | {"personal_data": False, "hosting": "non_eu_cloud", "transfer_mechanism": "scc"})
    assert c.facts["gdpr.third_country_transfer"] is False and c.facts["gdpr.tia_required"] is False


# ---------------------------------------------------------------- dokumenterne
def test_approved_tia_and_tpa_implement_their_requirements(svc, make_system, chat):
    s = make_system(chat | {"third_country_access": "yes", "transfer_mechanism": "scc"})
    assert {"tia", "tpa"} <= _docs(s)
    for tid in ("tia", "tpa"):
        s = svc.create_artefact(s.id, tid)
    md = A.render(s, "tia")
    assert "Standardkontraktbestemmelser" in md and "Eksempel AI-leverandør ApS" in md
    s = approve(svc, s, "tia")
    s = approve(svc, s, "tpa")
    status = {o.requirement_id: o.status for o in s.obligations}
    assert status["GDPR-TIA"] == "implemented" and status["DORA-ART28-4"] == "implemented"


def test_ropa_shows_transfer_basis_and_tia(svc, make_system, chat):
    s = make_system(chat | {"third_country_access": "yes", "transfer_mechanism": "scc"})
    s = svc.create_artefact(s.id, "tia")
    s = svc.create_artefact(s.id, "ropa")
    line = A.render(s, "ropa")
    assert "grundlag: Standardkontraktbestemmelser" in line
    assert s.artefacts["tia"].id in line


def test_fasttrack_agent_is_covered_by_platform(svc, monkeypatch):
    from ai_governance import fasttrack as ft, views
    from test_fasttrack import ALL_NO, BASIS, REFS
    monkeypatch.setattr(ft, "coverage_refs", lambda pid: dict(REFS))
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    assert s.classification.facts["gdpr.tia_required"] is True
    docs = {d["type"]: d for d in views.state(svc.store, s)["documents"]}
    assert docs["tia"]["covered"]["reference"] == "TIA-3" and docs["tpa"]["covered"]["reference"] == "TPA-11"
