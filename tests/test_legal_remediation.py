"""specs/011 – juridisk afhjælpning: adversarielle tests (R2-01..R2-31).

Testene afprøver grænsetilfælde, modstridende svar og forsøg på at omgå kontrollerne. De dokumenterer, hvad
værktøjet gør – ikke at en vurdering er juridisk korrekt i en konkret sag.
"""
from datetime import date

import pytest

from ai_governance import knowledge
from ai_governance.classification import classify
from ai_governance.incidents import duties
from ai_governance.models import Decision
from ai_governance.obligations import derive


def ids(c):
    return {o.requirement_id for o in derive(c)}


def obs(c, as_of=None):
    return {o.requirement_id: o for o in derive(c, as_of=as_of)}


@pytest.fixture
def chat(load_example):
    return load_example("pensionsraadgiver-chat.yaml")


@pytest.fixture
def uw(load_example):
    return load_example("tae-helbredsvurdering.yaml")


def synth(base, **over):
    """Deployer af en billedgenerator (Art. 5(1)(ba)/(bb))."""
    return base | {"generates_content": True, "synthetic_media": ["images"], "synthetic_media_intimate_purpose": "no",
                   "synthetic_media_aup": True} | over


# ---------------------------------------------------------------- R2-01 art. 5(1)(ba)/(bb)
def test_ncii_csam_answer_is_not_prohibited_before_application_date(chat):
    c = classify(chat | {"prohibited_practices": ["ncii"]}, as_of="2026-12-01")
    assert c.facts["ai_act.risk_class"] != "prohibited"
    assert any("2026-12-02" in p for p in c.open_points)


def test_ncii_csam_answer_is_prohibited_from_application_date(chat):
    for p in ("ncii", "csam"):
        c = classify(chat | {"prohibited_practices": [p]}, as_of="2026-12-02")
        assert c.facts["ai_act.risk_class"] == "prohibited", p


def test_deployer_using_generator_for_intimate_material_is_prohibited(chat):
    c = classify(synth(chat, synthetic_media_intimate_purpose="yes"), as_of="2026-12-12")
    assert c.facts["ai_act.risk_class"] == "prohibited"


@pytest.mark.parametrize("purpose", ["unknown", "consent_based", None])
def test_unclear_or_consent_purpose_is_treated_as_prohibited_pending_review(chat, purpose):
    a = synth(chat, synthetic_media_intimate_purpose=purpose)
    if purpose is None:
        a.pop("synthetic_media_intimate_purpose")
    c = classify(a, as_of="2026-12-12")
    assert c.facts["ai_act.risk_class"] == "prohibited"
    assert c.facts["ai_act.prohibition_pending_review"] is True
    assert c.status in ("pending_legal_review", "pending_answers")


def test_provider_without_documented_safeguards_is_prohibited_pending_review(chat):
    a = synth(chat, sourcing="in_house", synthetic_media_safeguards=["none"])
    a.pop("vendor"); a.pop("modifies_purchased_system")
    c = classify(a, as_of="2026-12-12")
    assert c.facts["ai_act.is_provider"] is True
    assert c.facts["ai_act.risk_class"] == "prohibited" and c.facts["ai_act.prohibition_pending_review"] is True


def test_provider_with_safeguards_and_no_intimate_purpose_is_not_prohibited(chat):
    a = synth(chat, sourcing="in_house", synthetic_media_safeguards=["output_filters", "abuse_detection"])
    a.pop("vendor"); a.pop("modifies_purchased_system")
    c = classify(a, as_of="2026-12-12")
    assert c.facts["ai_act.risk_class"] != "prohibited"


def test_non_increasing_edit_only_is_not_synthetic_media_capable(chat):
    c = classify(synth(chat, synthetic_media=["edit_nonincreasing"]), as_of="2026-12-12")
    assert c.facts["ai_act.synthetic_media_capable"] is False
    assert c.facts["ai_act.risk_class"] != "prohibited"


def test_synthetic_media_question_gates_the_risk_class(chat):
    a = dict(chat); a.pop("synthetic_media")
    c = classify(a)
    assert c.facts["ai_act.risk_class"] == "undetermined"


# ---------------------------------------------------------------- R2-02 art. 6(3)/(4)
def _derog(uw):
    return uw | {"use_cases": ["emotion_recognition"], "profiling": False, "annex_iii_derogation": ["preparatory"],
                 "art6_3_material_influence": "no", "art6_3_no_significant_risk": "Kun forberedende udtræk."}


def test_derogation_cannot_be_self_approved_through_answers(uw):
    c = classify(_derog(uw))
    assert c.facts["ai_act.art6_3_status"] == "claimed" and c.facts["ai_act.risk_class"] == "high"
    assert c.status == "pending_legal_review"
    assert "AIA-ART6-4" in ids(c)


@pytest.mark.parametrize("mi", ["yes", "unknown"])
def test_material_influence_blocks_derogation(uw, mi):
    c = classify(_derog(uw) | {"art6_3_material_influence": mi})
    assert c.facts["ai_act.art6_3_status"] == "not_claimed" and c.facts["ai_act.risk_class"] == "high"


def test_missing_justification_blocks_derogation(uw):
    c = classify(_derog(uw) | {"art6_3_no_significant_risk": "  "})
    assert c.facts["ai_act.art6_3_status"] == "not_claimed"


def test_approval_lapses_when_basis_changes(uw):
    a = _derog(uw)
    c = classify(a)
    dec = Decision(kind="art6_3", outcome="approved", rationale="ok", decided_by="legal", reference="EU-1",
                   basis=c.facts["ai_act.art6_3_basis"])
    assert classify(a, {"art6_3": dec}).facts["ai_act.risk_class"] in ("minimal", "limited")
    changed = classify(a | {"art6_3_no_significant_risk": "Ny begrundelse"}, {"art6_3": dec})
    assert changed.facts["ai_act.art6_3_status"] == "claimed" and changed.facts["ai_act.risk_class"] == "high"
    assert any(i.id == "art6_3_decision_stale" for i in changed.issues)


def test_rejected_derogation_keeps_high_risk(uw):
    a = _derog(uw)
    c = classify(a)
    dec = Decision(kind="art6_3", outcome="rejected", rationale="nej", decided_by="legal", basis=c.facts["ai_act.art6_3_basis"])
    assert classify(a, {"art6_3": dec}).facts["ai_act.risk_class"] == "high"


def test_provider_approval_without_eu_registration_leaves_open_point(svc, make_system, uw):
    """specs/013 FR-4 (R3-09): det er uafklaret, hvornår art. 49(2)-registreringen kan ske (U-1). Godkendelsen kræver
    derfor ikke referencen, men et åbent punkt til Legal står, indtil den er registreret."""
    s = make_system(_derog(uw))
    s = svc.record_decision(s.id, "art6_3", "approved", "Snævert proceduremæssigt, art. 6(3)(a)")
    c = s.classification
    assert c.facts["ai_act.art6_3_status"] == "approved"
    # specs/014 FR-9: en sporet opfølgning (åbent punkt), der ikke holder status i "afventer Legal"
    assert not any(i.id == "art49_registration_pending" for i in c.issues) and c.status != "pending_legal_review"
    assert any("art. 49(2)" in p and p.startswith("Opfølgning") for p in c.open_points)
    s = svc.record_decision(s.id, "art6_3", "approved", "Snævert proceduremæssigt, art. 6(3)(a)", reference="EU-DB-2027-0042")
    assert s.classification.facts["ai_act.art6_3_status"] == "approved"
    assert not any("EU-databasen" in p for p in s.classification.open_points)
    assert list(svc.store.events(s.id))[-1]["action"] == "decision.recorded"


def test_service_refuses_decision_without_rationale_or_claim(svc, make_system, chat):
    s = make_system(chat)
    with pytest.raises(ValueError, match="begrundelse"):
        svc.record_decision(s.id, "art6_3", "approved", " ")
    with pytest.raises(ValueError, match="ikke gjort gældende"):
        svc.record_decision(s.id, "art6_3", "approved", "x")
    with pytest.raises(ValueError, match="Ugyldigt udfald"):
        svc.record_decision(s.id, "art6_3", "maybe", "x")


# ---------------------------------------------------------------- R2-03 anvendelsestidspunkter
def test_high_risk_obligations_are_future_until_2027_12_02(uw):
    o = obs(classify(uw, as_of="2026-12-12"), as_of="2026-12-12")
    assert o["AIA-ART9"].applicability == "future" and o["AIA-ART9"].applies_from == "2027-12-02"
    assert o["AIA-ART4"].applicability == "current"
    later = obs(classify(uw, as_of="2027-12-02"), as_of="2027-12-02")
    assert later["AIA-ART9"].applicability == "current"


def test_legacy_system_without_significant_change_is_transitional(uw):
    # specs/012 FR-3: overgangsreglen anvendes først, når Legal har bekræftet grundlaget
    a = uw | {"lifecycle_stage": "production", "placed_on_market_date": "2025-03-01", "significant_change_after_cutoff": "no"}
    c = classify(a, as_of="2028-01-01")
    assert c.facts["ai_act.art111_2_status"] == "claimed"
    assert obs(c, as_of="2028-01-01")["AIA-ART9"].applicability == "current"
    dec = Decision(kind="art111_2", outcome="confirmed", rationale="Dato verificeret", decided_by="legal",
                   basis=c.facts["ai_act.art111_2_basis"])
    o = obs(classify(a, {"art111_2": dec}, as_of="2028-01-01"), as_of="2028-01-01")
    assert o["AIA-ART9"].applicability == "not_applicable_transitional"
    a["significant_change_after_cutoff"] = "unknown"   # ved tvivl: omfattet
    assert obs(classify(a, as_of="2028-01-01"), as_of="2028-01-01")["AIA-ART9"].applicability == "current"


def test_obligation_status_needs_reconfirmation_when_requirement_text_changes(uw):
    c = classify(uw)
    first = derive(c)
    ob = next(o for o in first if o.requirement_id == "AIA-ART4")
    ob.status, ob.status_hash = "implemented", "000000000000"   # status sat mod en ældre kravtekst
    again = {o.requirement_id: o for o in derive(c, first)}
    assert again["AIA-ART4"].status == "implemented" and again["AIA-ART4"].reconfirm is True


def test_classification_is_deterministic_and_versioned(uw):
    a, b = classify(uw, as_of="2026-12-12"), classify(uw, as_of="2026-12-12")
    assert a.facts == b.facts and a.rule_version == b.rule_version == knowledge.rule_version()
    assert a.as_of == "2026-12-12"


# ---------------------------------------------------------------- R2-04..R2-11 DPIA i lag
def test_employees_are_vulnerable_without_hr_use(chat):
    c = classify(chat | {"data_subjects": ["employees"], "use_cases": ["internal_productivity"], "pension_advice": None})
    assert "vulnerable_subjects" in c.facts["gdpr.dpia_criteria"]


def test_new_tech_and_vulnerable_subjects_hit_datatilsynet_item_4(chat):
    c = classify(chat | {"data_subjects": ["employees"], "use_cases": ["internal_productivity"],
                         "data_subject_count": "small", "share_of_customer_base": "small"})
    assert "dk4_new_technology" in c.facts["gdpr.dpia_national_basis"]
    assert c.facts["gdpr.dpia_status"] == "required"


def test_high_risk_ai_is_internal_policy_not_art35_3(uw):
    f = classify(uw).facts
    assert "ai_high_risk" not in f["gdpr.dpia_mandatory_basis"]
    assert f["gdpr.dpia_policy_basis"]


def test_controller_cannot_decide_away_a_mandatory_dpia(svc, make_system, uw):
    s = make_system(uw)
    with pytest.raises(ValueError, match="kan ikke fraviges"):
        svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Vi mener ikke", dpo_advice="Enig")


def test_dpia_screening_decision_requires_dpo_advice_and_lapses(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    assert s.classification.facts["gdpr.dpia_status"] == "pending_controller_decision"
    with pytest.raises(ValueError, match="DPO"):
        svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Aggregeret output")
    s = svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregeret output om porteføljen", dpo_advice="Enig – ingen høj risiko ved aggregater",
                            dpo_name="Dorte DPO")
    assert s.classification.facts["gdpr.dpia_status"] == "decided_not_required"
    assert {o.requirement_id: o.status for o in s.obligations}["GDPR-DPIA-SCREEN"] == "implemented"
    s, _ = svc.record_answers(s.id, {"location_data": True})
    assert s.classification.facts["gdpr.dpia_status"] != "decided_not_required"


def test_proposed_risks_are_unscored(svc, make_system, uw):
    s = svc.create_dpia(make_system(uw).id)
    assert s.dpia.risks and all(r.likelihood is None and r.severity is None and r.proposed for r in s.dpia.risks)


def test_dpo_cannot_approve_own_dpia(tmp_path, uw):
    from ai_governance.service import GovernanceService
    from ai_governance.store import Store
    store = Store(tmp_path / "x.db")
    svc = GovernanceService(store, actor="Dorte DPO")
    s = svc.create(); svc.record_answers(s.id, uw, source="import"); svc.create_dpia(s.id)
    d = store.get(s.id).dpia
    risks = [r.model_dump() | {"likelihood": 2, "severity": 2, "residual_likelihood": 1, "residual_severity": 1} for r in d.risks]
    svc.update_dpia(s.id, {"sections": {"necessity": "x"}, "risks": risks, "dpo_name": "dorte dpo", "dpo_advice": "ok",
                           "residual_high_risk": False, "residual_rationale": "lav"})
    svc.set_dpia_status(s.id, "dpo_review")
    with pytest.raises(ValueError, match="DPO'en rådgiver"):
        svc.set_dpia_status(s.id, "approved")


def test_residual_score_alone_does_not_trigger_prior_consultation(svc, make_system, uw):
    from ai_governance import dpia as dm
    s = svc.create_dpia(make_system(uw).id)
    d = s.dpia.model_copy(update={"risks": [r.model_copy(update={"residual_likelihood": 4, "residual_severity": 4}) for r in s.dpia.risks]})
    assert dm.score_warnings(d) and dm.requires_prior_consultation(d) is False


# ---------------------------------------------------------------- R2-18 konsistens
def test_contradictory_answers_mark_classification_inconsistent_and_conservative(chat):
    c = classify(chat | {"personal_data": False, "special_categories": True})
    assert c.status == "inconsistent"
    assert c.facts["gdpr.personal_data"] is True


def test_none_plus_concrete_prohibited_practice_uses_the_practice(chat):
    c = classify(chat | {"prohibited_practices": ["none", "social_scoring"]})
    assert c.status == "inconsistent" and c.facts["ai_act.risk_class"] == "prohibited"


def test_inconsistent_system_cannot_sync_or_be_approved(svc, make_system, chat):
    from ai_governance.sync import sync
    s = make_system(chat | {"profiling": True, "affects_natural_persons": False})
    assert s.classification.status == "inconsistent"
    assert sync(svc.store, s.id, "servicenow", apply=True).action == "failed"
    with pytest.raises(ValueError, match="modstridende"):
        svc.record_decision(s.id, "dpia_screening", "dpia_required", "x", dpo_advice="y")


# ---------------------------------------------------------------- R2-12..R2-15 roller
def test_unknown_modification_assumes_provider(chat):
    c = classify(chat | {"modifies_purchased_system": "unknown"})
    assert c.facts["ai_act.is_provider"] is True
    assert c.status != "complete"


def test_deployer_obligations_split_by_article(uw):
    a = uw | {"sourcing": "saas", "vendor": "V", "modifies_purchased_system": "none", "external_services": True,
              "sii_outsourcing": "no"}
    i = ids(classify(a))
    assert {"AIA-ART26-1-2-D", "AIA-ART26-5-D", "AIA-ART27"} <= i
    assert not {"AIA-ART9", "AIA-ART17"} & i   # udbyderkrav


def test_incident_duties_depend_on_role(uw):
    prov = duties(classify(uw), death=True)
    assert prov["rule"] == "provider_art73" and any(d["id"] == "dora_classify" for d in prov["duties"])
    dep = duties(classify(uw | {"sourcing": "saas", "vendor": "V", "modifies_purchased_system": "none"}))
    assert dep["rule"] == "deployer_art26_5"
    assert duties(classify(uw), serious=False)["rule"] == "dora_only"


# ---------------------------------------------------------------- R2-19 art. 22 (SCHUFA)
@pytest.mark.parametrize("det", ["yes", "unknown", None])
def test_decisive_decision_support_counts_as_art22(chat, det):
    a = chat | {"decision_role": "decision_support", "legal_or_similar_effect": True}
    if det is not None:
        a["output_determining"] = det
    assert classify(a).facts["gdpr.art22"] is True


def test_genuine_human_decision_is_not_art22(chat):
    a = chat | {"decision_role": "decision_support", "legal_or_similar_effect": True, "output_determining": "no"}
    assert classify(a).facts["gdpr.art22"] is False


# ---------------------------------------------------------------- R2-16/17/22..26 sektor
def test_dora_exit_plan_only_for_critical_functions(chat):
    assert "DORA-ART28-8" not in ids(classify(chat))
    assert "DORA-ART28-8" in ids(classify(chat | {"supports_critical_function": "yes"}))


def test_ict_service_is_not_sii_outsourcing_by_default(chat):
    assert "PEN-SII-OUTS" not in ids(classify(chat | {"supports_critical_function": "yes"}))
    assert "PEN-SII-OUTS" in ids(classify(chat | {"sii_outsourcing": "unknown", "sii_critical_function": "unknown"}))


def test_fal3a_applies_to_claims_too(load_example):
    # FAL § 3 a (LOV 638/2016) gælder "i forbindelse med eller efter indgåelse" – også ved skadesbehandling
    a = load_example("tae-sagsbehandling.yaml")
    assert "PEN-FAL3A-CHECK" in ids(classify(a))
    a.pop("genetic_family_history")
    assert classify(a).facts["dk.fal3a_risk"] is True


def test_gender_neutral_pricing_for_underwriting(uw):
    assert "PEN-GENDER" in ids(classify(uw))


def test_idd_suitability_only_for_ibip(chat):
    assert "PEN-IDD-30" not in ids(classify(chat))
    assert "PEN-IDD-30" in ids(classify(chat | {"ibip": "unknown"}))


def test_eiopa_opinion_excludes_high_risk(uw, load_example):
    assert "PEN-EIOPA-AI" not in ids(classify(uw))
    assert "PEN-EIOPA-AI" in ids(classify(load_example("tae-sagsbehandling.yaml")))


# ---------------------------------------------------------------- R2-27 kildetyper
def test_every_requirement_has_source_type_and_verification():
    for r in knowledge.requirements():
        assert r.source_type and r.verification, r.id
        if r.verification == "verified_primary":
            assert r.verified_on, r.id


def test_internal_policy_is_never_presented_as_law():
    by = {r.id: r for r in knowledge.requirements()}
    assert by["PEN-MRM"].source_type == "internal_policy"
    assert by["PEN-FAIR-PRICING"].source_type == "supervisory_by_analogy"
    assert by["PEN-EIOPA-AI"].source_type == "supervisory"


def test_report_states_it_is_not_legal_approval(svc, make_system, uw):
    from ai_governance.report import render
    md = render(make_system(uw))
    assert "ikke en juridisk godkendelse" in md and "regelversion" in md


def test_traceability_matrix_is_current():
    from pathlib import Path
    import importlib.util
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("bt", root / "scripts" / "build_traceability.py")
    bt = importlib.util.module_from_spec(spec); spec.loader.exec_module(bt)
    assert (root / "docs" / "traceability.md").read_text(encoding="utf-8") == bt.build(), \
        "Kør python scripts/build_traceability.py"
