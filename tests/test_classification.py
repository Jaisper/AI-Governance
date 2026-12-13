"""US2 – referencescenarier (SC-002)."""
import pytest

from ai_governance.classification import classify


def ids(system):
    return {o.requirement_id for o in system.obligations}


def test_underwriting_is_high_risk(make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    f = s.classification.facts
    assert f["ai_act.risk_class"] == "high"
    assert f["ai_act.annex_iii"] == ["5c"]
    assert f["ai_act.role"] == "provider_and_deployer"
    assert f["gdpr.dpia_required"] is True
    assert s.classification.governance_tier == 1
    # specs/011: krav opdelt pr. rolle og artikel (R2-12, R2-16); EIOPA's udtalelse omfatter ikke højrisiko (pkt. 2.6, R2-24)
    assert {"AIA-ART9", "AIA-ART14-P", "AIA-ART26-1-2-D", "AIA-ART27", "GDPR-ART35", "DORA-ART11",
            "PEN-FAIR-PRICING", "PEN-FAL3A-CHECK", "PEN-HEALTH-DATA", "PEN-SII-ACT", "PEN-MRM", "PEN-SII-GOV"} <= ids(s)
    assert "PEN-EIOPA-AI" not in ids(s)
    assert not {"AIA-ART50-1-P", "AIA-ART50-VERIFY-D"} & ids(s)
    assert "PEN-FAL3A" not in ids(s)


def test_pension_chat_is_limited_with_gpai_and_third_party(make_system, load_example):
    s = make_system(load_example("pensionsraadgiver-chat.yaml"))
    f = s.classification.facts
    assert f["ai_act.risk_class"] == "limited"
    assert f["ai_act.role"] == "deployer"
    assert f["dora.third_party"] is True
    # specs/011: art. 50(1) er udbyderens pligt (idriftsætteren verificerer); IDD-krav opdelt (art. 20 / art. 30, R2-25)
    assert {"AIA-ART50-VERIFY-D", "AIA-GPAI-DEPLOY", "DORA-ART28", "GDPR-ART28", "AIA-ART4", "PEN-IDD-20", "PEN-IDD-POG"} <= ids(s)
    assert "AIA-ART9" not in ids(s)
    assert s.classification.governance_tier == 2


def test_prohibited_practice(load_example):
    a = load_example("pensionsraadgiver-chat.yaml") | {"prohibited_practices": ["social_scoring"]}
    c = classify(a)
    assert c.facts["ai_act.risk_class"] == "prohibited"
    assert c.governance_tier == 1
    assert c.open_points[0].startswith("FORBUDT")


def test_art6_3_derogation_without_profiling(load_example):
    # Udbyder (intern udvikling), bilag III uden indbygget profilering (1c over for kunder)
    # specs/011 (R2-02): højrisiko, indtil Legal/Compliance har godkendt art. 6(4)-vurderingen
    from ai_governance.models import Decision
    a = load_example("tae-helbredsvurdering.yaml") | {"use_cases": ["emotion_recognition"], "profiling": False,
                                                      "annex_iii_derogation": ["preparatory"],
                                                      "art6_3_material_influence": "no",
                                                      "art6_3_no_significant_risk": "Kun forberedende udtræk."}
    c = classify(a)
    assert c.facts["ai_act.art6_3_status"] == "claimed" and c.facts["ai_act.risk_class"] == "high"
    dec = Decision(kind="art6_3", outcome="approved", rationale="ok", decided_by="legal", reference="EU-DB-1",
                   basis=c.facts["ai_act.art6_3_basis"])
    c = classify(a, {"art6_3": dec})
    assert c.facts["ai_act.risk_class"] in ("minimal", "limited")
    assert c.facts["ai_act.art6_3_derogation"] is True


def test_derogation_blocked_by_profiling(load_example):
    a = load_example("tae-helbredsvurdering.yaml") | {"annex_iii_derogation": ["preparatory"]}
    assert classify(a).facts["ai_act.risk_class"] == "high"


def test_fraud_detection_alone_not_high(load_example):
    a = load_example("tae-helbredsvurdering.yaml") | {"use_cases": ["fraud_detection"]}
    assert classify(a).facts["ai_act.risk_class"] == "minimal"


def test_unknown_cif_is_conservative(load_example):
    a = load_example("pensionsraadgiver-chat.yaml") | {"supports_critical_function": "unknown"}
    c = classify(a)
    assert c.facts["dora.supports_cif"] is True
    assert c.facts["dora.cif_unknown"] is True
    assert c.governance_tier == 1
    assert any("kritisk eller vigtig" in p for p in c.open_points)


def test_rules_only_out_of_scope(load_example):
    a = load_example("tae-helbredsvurdering.yaml") | {"techniques": ["rules_only"]}
    c = classify(a)
    assert c.facts["ai_act.risk_class"] == "out_of_scope"
    assert c.facts["dora.in_scope"] is True  # stadig et IKT-aktiv


def test_statistical_needs_scope_review(make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml") | {"techniques": ["statistical"]})
    assert s.classification.facts["ai_act.risk_class"] == "high"
    assert "AIA-SCOPE-REVIEW" in ids(s)


def test_purchased_substantially_modified_becomes_provider(load_example):
    a = load_example("pensionsraadgiver-chat.yaml") | {"modifies_purchased_system": True}
    assert classify(a).facts["ai_act.is_provider"] is True


@pytest.mark.parametrize("override", [{}, {"techniques": ["rules_only"]}, {"techniques": ["statistical"]},
                                      {"prohibited_practices": ["manipulation"]}, None])
def test_every_conclusion_has_reference(load_example, override):
    a = {} if override is None else load_example("tae-helbredsvurdering.yaml") | override
    assert all(r.reference for r in classify(a).rationale)


def test_deterministic(load_example):
    a = load_example("tae-helbredsvurdering.yaml")
    assert classify(a).model_dump() == classify(a).model_dump()


# ---------- Pension (feature 003) ----------

def test_underwriting_savings_only_not_annex_iii(load_example):
    a = load_example("tae-helbredsvurdering.yaml") | {"insurance_lines": ["pension_savings"]}
    c = classify(a)
    assert c.facts["ai_act.annex_iii"] == []
    assert c.facts["ai_act.risk_class"] != "high"
    assert c.facts["pen.life_health_cover"] is False


def test_underwriting_unknown_lines_is_conservative(load_example):
    a = load_example("tae-helbredsvurdering.yaml")
    a.pop("insurance_lines")
    c = classify(a)
    assert c.facts["ai_act.annex_iii"] == ["5c"]
    assert any("insurance_lines" in p for p in c.open_points)


def test_genetic_data_is_critical(make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml") | {"genetic_family_history": True})
    ob = {o.requirement_id: o for o in s.obligations}
    assert ob["PEN-FAL3A"].severity == "critical"
    assert s.obligations[0].severity == "critical"
    assert any("§ 3 a" in p for p in s.classification.open_points)


def test_genetic_unanswered_is_conservative(load_example):
    a = load_example("tae-helbredsvurdering.yaml")
    a.pop("genetic_family_history")
    assert classify(a).facts["dk.fal3a_risk"] is True


def test_tae_claims_not_annex_iii_but_sector_and_dpia(make_system, load_example):
    s = make_system(load_example("tae-sagsbehandling.yaml"))
    f = s.classification.facts
    assert f["ai_act.annex_iii"] == []
    assert f["ai_act.risk_class"] == "minimal"
    assert f["use.claims"] is True
    assert f["gdpr.dpia_required"] is True
    # specs/011 (R2-17): Solvens II-outsourcing vurderes særskilt; eksemplet er software brugt af egne medarbejdere
    assert {"PEN-CLAIMS", "PEN-HEALTH-DATA", "GDPR-ART35", "PEN-EIOPA-AI"} <= ids(s)
    assert "PEN-SII-OUTS" not in ids(s)
    assert "PEN-FAIR-PRICING" not in ids(s)
    assert s.classification.governance_tier == 1


def test_longevity_model_actuarial(make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    f = s.classification.facts
    assert f["ai_act.risk_class"] == "minimal"
    assert f["sii.provisions_impact"] is True
    assert {"PEN-SII-ACT", "PEN-SII-RISK", "PEN-MRM"} <= ids(s)
    assert s.classification.governance_tier == 2


def test_actuarial_unanswered_provisions_is_conservative(load_example):
    a = load_example("levetidsmodel.yaml")
    a.pop("affects_provisions")
    assert classify(a).facts["sii.provisions_impact"] is True


def test_no_bank_requirements_left():
    from ai_governance import knowledge
    ids_ = {r.id for r in knowledge.requirements()}
    assert not {i for i in ids_ if i.startswith("FIN-")}
    text = " ".join(r.reference + r.summary for r in knowledge.requirements())
    for word in ("CCD2", "CRR", "EBA/GL/2020/06", "MiFID"):
        assert word not in text
