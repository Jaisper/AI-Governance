"""US1 – spørgeskema, validering, kilder og bekræftelse."""
import pytest

from ai_governance import knowledge
from ai_governance.intake.engine import ValidationError, normalise, open_questions


def test_conditional_vendor_question(svc):
    s = svc.create()
    svc.record_answers(s.id, {"sourcing": "in_house"})
    assert "vendor" not in {q.id for q in open_questions(svc.store.get(s.id))}
    svc.record_answers(s.id, {"sourcing": "saas"})
    assert "vendor" in {q.id for q in open_questions(svc.store.get(s.id))}


def test_invalid_answer_rejected_and_not_saved(svc):
    s = svc.create()
    _, errors = svc.record_answers(s.id, {"sourcing": "stjålet"})
    assert errors and "sourcing" not in svc.store.get(s.id).answers


def test_normalise_variants():
    q = knowledge.questionnaire().by_id()
    assert normalise(q["uses_gpai"], "Ja") is True
    assert normalise(q["sourcing"], "Købt som tjeneste i skyen (SaaS)") == "saas"
    assert normalise(q["use_cases"], "claims_disability, fraud_detection") == ["claims_disability", "fraud_detection"]
    with pytest.raises(ValidationError):
        normalise(q["prohibited_practices"], ["none", "social_scoring"])


def test_pension_follow_up_questions(svc):
    s = svc.create()
    svc.record_answers(s.id, {"use_cases": ["underwriting_life_health"]})
    open_ids = {q.id for q in open_questions(svc.store.get(s.id))}
    assert {"insurance_lines", "genetic_family_history"} <= open_ids
    assert "affects_provisions" not in open_ids
    svc.record_answers(s.id, {"use_cases": ["actuarial"]})
    open_ids = {q.id for q in open_questions(svc.store.get(s.id))}
    assert "affects_provisions" in open_ids and "genetic_family_history" not in open_ids


def test_external_answers_unconfirmed_until_confirmed(svc):
    s = svc.create()
    svc.record_answers(s.id, {"system_name": "X"}, source="servicenow")
    sys_ = svc.store.get(s.id)
    assert sys_.answers["system_name"].confirmed is False
    assert "system_name" in {q.id for q in open_questions(sys_)}
    svc.confirm(s.id, ["system_name"])
    assert svc.store.get(s.id).answers["system_name"].confirmed is True


def test_out_of_order_answer_kept_but_excluded(svc):
    s = svc.create()
    svc.record_answers(s.id, {"vendor": "Leverandør A", "external_services": False})  # før sourcing
    sys_ = svc.store.get(s.id)
    assert "vendor" in sys_.answers
    assert sys_.classification.facts["dora.third_party"] is False
    svc.record_answers(s.id, {"sourcing": "saas"})
    assert svc.store.get(s.id).classification.facts["dora.third_party"] is True


def test_status_preserved_on_reclassify(make_system, svc, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    svc.set_obligation_status(s.id, "AIA-ART14-P", "implemented", evidence_ref="DF-CTRL-1")
    svc.record_answers(s.id, {"monitoring": "Ugentlig overvågning"})
    obs = {o.requirement_id: o.status for o in svc.store.get(s.id).obligations}
    assert obs["AIA-ART14-P"] == "implemented"


def test_complete_example_has_no_missing_required(make_system, load_example):
    from ai_governance.intake.engine import missing_required
    for ex in ("tae-helbredsvurdering.yaml", "pensionsraadgiver-chat.yaml", "tae-sagsbehandling.yaml", "levetidsmodel.yaml"):
        assert missing_required(make_system(load_example(ex))) == []
