"""US2 – referencescenarier (SC-002)."""
import pytest

from ai_governance.classification import classify


def ids(system):
    return {o.requirement_id for o in system.obligations}


def test_credit_scoring_is_high_risk(make_system, load_example):
    s = make_system(load_example("kreditscoring.yaml"))
    f = s.classification.facts
    assert f["ai_act.risk_class"] == "high"
    assert f["ai_act.annex_iii"] == ["5b"]
    assert f["ai_act.role"] == "provider_and_deployer"
    assert f["gdpr.dpia_required"] is True
    assert s.classification.governance_tier == 1
    assert {"AIA-ART9", "AIA-ART14", "AIA-ART26", "AIA-ART27", "GDPR-ART35", "FIN-CCD2-ART18", "FIN-EBA-LOM", "DORA-ART11-12"} <= ids(s)
    assert "AIA-ART50" not in ids(s)


def test_chatbot_is_limited_with_gpai_and_third_party(make_system, load_example):
    s = make_system(load_example("kundeservice-chatbot.yaml"))
    f = s.classification.facts
    assert f["ai_act.risk_class"] == "limited"
    assert f["ai_act.role"] == "deployer"
    assert f["dora.third_party"] is True
    assert {"AIA-ART50", "AIA-GPAI-DEPLOY", "DORA-ART28", "GDPR-ART28", "AIA-ART4"} <= ids(s)
    assert "AIA-ART9" not in ids(s)
    assert s.classification.governance_tier == 2


def test_prohibited_practice(load_example):
    a = load_example("kundeservice-chatbot.yaml") | {"prohibited_practices": ["social_scoring"]}
    c = classify(a)
    assert c.facts["ai_act.risk_class"] == "prohibited"
    assert c.governance_tier == 1
    assert c.open_points[0].startswith("FORBUDT")


def test_art6_3_derogation_without_profiling(load_example):
    a = load_example("kreditscoring.yaml") | {"profiling": False, "annex_iii_derogation": ["preparatory"]}
    c = classify(a)
    assert c.facts["ai_act.risk_class"] in ("minimal", "limited")
    assert c.facts["ai_act.art6_3_derogation"] is True


def test_derogation_blocked_by_profiling(load_example):
    a = load_example("kreditscoring.yaml") | {"annex_iii_derogation": ["preparatory"]}
    assert classify(a).facts["ai_act.risk_class"] == "high"


def test_fraud_detection_alone_not_high(load_example):
    a = load_example("kreditscoring.yaml") | {"use_cases": ["fraud_detection"]}
    a.pop("consumer_credit")
    assert classify(a).facts["ai_act.risk_class"] == "minimal"


def test_unknown_cif_is_conservative(load_example):
    a = load_example("kundeservice-chatbot.yaml") | {"supports_critical_function": "unknown"}
    c = classify(a)
    assert c.facts["dora.supports_cif"] is True
    assert c.facts["dora.cif_unknown"] is True
    assert c.governance_tier == 1
    assert any("kritisk eller vigtig" in p for p in c.open_points)


def test_rules_only_out_of_scope(load_example):
    a = load_example("kreditscoring.yaml") | {"techniques": ["rules_only"]}
    c = classify(a)
    assert c.facts["ai_act.risk_class"] == "out_of_scope"
    assert c.facts["dora.in_scope"] is True  # stadig et IKT-aktiv


def test_statistical_needs_scope_review(make_system, load_example):
    s = make_system(load_example("kreditscoring.yaml") | {"techniques": ["statistical"]})
    assert s.classification.facts["ai_act.risk_class"] == "high"
    assert "AIA-SCOPE-REVIEW" in ids(s)


def test_purchased_substantially_modified_becomes_provider(load_example):
    a = load_example("kundeservice-chatbot.yaml") | {"modifies_purchased_system": True}
    assert classify(a).facts["ai_act.is_provider"] is True


@pytest.mark.parametrize("override", [{}, {"techniques": ["rules_only"]}, {"techniques": ["statistical"]},
                                      {"prohibited_practices": ["manipulation"]}, None])
def test_every_conclusion_has_reference(load_example, override):
    a = {} if override is None else load_example("kreditscoring.yaml") | override
    assert all(r.reference for r in classify(a).rationale)


def test_deterministic(load_example):
    a = load_example("kreditscoring.yaml")
    assert classify(a).model_dump() == classify(a).model_dump()
