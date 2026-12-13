"""specs/012 – livscyklus: godkendelser og vurderinger, der forældes (R3-01 – R3-05).

Testene afprøver, at en godkendelse kun gælder for det grundlag, den blev givet på, at en forældet vurdering
opdages og blokerer synkronisering, og at overgangsreglen i art. 111(2) kræver ibrugtagning og Legals bekræftelse.
"""
from datetime import date

import pytest

from ai_governance import lifecycle
from ai_governance.classification import classify
from ai_governance.mapping import build_payload
from ai_governance.models import Decision
from ai_governance.obligations import derive
from ai_governance.service import GovernanceService
from ai_governance.sync import sync


@pytest.fixture
def store(svc):
    return svc.store


@pytest.fixture
def uw(load_example):
    return load_example("tae-helbredsvurdering.yaml")


@pytest.fixture
def chat(load_example):
    return load_example("pensionsraadgiver-chat.yaml")


def _approve_dpia(svc, sid, dpo="Dorte DPO"):
    svc.create_dpia(sid)
    d = svc.store.get(sid).dpia
    risks = [r.model_dump() | {"likelihood": 2, "severity": 2, "residual_likelihood": 1, "residual_severity": 1,
                               "measures": "Foranstaltning"} for r in d.risks]
    svc.update_dpia(sid, {"sections": {k: "Tekst" for k in d.sections} | {"necessity": "Nødvendig"}, "risks": risks,
                          "dpo_name": dpo, "dpo_advice": "Kan godkendes", "residual_high_risk": False,
                          "residual_rationale": "Lav restrisiko"})
    svc.set_dpia_status(sid, "dpo_review")
    return svc.set_dpia_status(sid, "approved")


def _approve_doc(svc, sid, type_id):
    from ai_governance import artefacts
    svc.create_artefact(sid, type_id)
    t = artefacts.get_type(type_id)
    svc.update_artefact(sid, type_id, {"sections": {s["id"]: "Tekst" for s in t["sections"]}, "reviewer": "Revisor"})
    s = svc.store.get(sid)
    for target in ("review", "approved"):
        if target in artefacts.transitions(t)[s.artefacts[type_id].status]:
            s = svc.set_artefact_status(sid, type_id, target)
    return s


# ---------------------------------------------------------------- FR-1 godkendelser bundet til grundlag (R3-01)
def test_approved_dpia_stores_basis_and_is_current(svc, make_system, uw):
    s = _approve_dpia(svc, make_system(uw).id)
    assert s.dpia.status == "approved" and s.dpia.approved_basis and not s.dpia.needs_review
    assert lifecycle.assessment(s)["current"]


def test_approved_dpia_needs_review_when_screening_changes(svc, make_system, uw):
    sid = make_system(uw).id
    _approve_dpia(svc, sid)
    s, _ = svc.record_answers(sid, {"special_data_types": ["health", "genetic"], "data_combination": True})
    assert s.dpia.status == "approved" and s.dpia.needs_review          # status bevares som bevis
    assert "approval_stale.dpia" in {i.id for i in s.classification.issues}
    assert s.classification.status != "complete"
    art35 = next(o for o in s.obligations if o.requirement_id == "GDPR-ART35")
    assert art35.status == "implemented" and art35.reconfirm
    assert build_payload(s, "decision_focus")["asset"]["dpia_status"] == "needs_review"
    actions = [e["action"] for e in svc.store.events(sid)]
    assert actions.count("approval.needs_review") == 1


def test_unrelated_change_does_not_invalidate_dpia(svc, make_system, uw):
    sid = make_system(uw).id
    _approve_dpia(svc, sid)
    s, _ = svc.record_answers(sid, {"system_owner": "ny.ejer"})
    assert not s.dpia.needs_review


def test_reapproval_clears_needs_review(svc, make_system, uw):
    sid = make_system(uw).id
    _approve_dpia(svc, sid)
    svc.record_answers(sid, {"data_combination": True})
    svc.set_dpia_status(sid, "draft", "Gennemgås igen")
    svc.set_dpia_status(sid, "dpo_review")
    s = svc.set_dpia_status(sid, "approved")
    assert not s.dpia.needs_review and "approval_stale.dpia" not in {i.id for i in s.classification.issues}


def test_reverting_the_change_restores_validity(svc, make_system, uw):
    sid = make_system(uw).id
    _approve_dpia(svc, sid)
    svc.record_answers(sid, {"data_combination": True})
    s, _ = svc.record_answers(sid, {"data_combination": uw.get("data_combination", False)})
    assert not s.dpia.needs_review


def test_approved_fria_needs_review_when_risk_class_changes(svc, make_system, uw):
    sid = make_system(uw).id
    _approve_doc(svc, sid, "fria")
    s, _ = svc.record_answers(sid, {"use_cases": ["document_processing"], "feeds_annex_iii_decision": ["none"]})
    assert s.artefacts["fria"].status == "approved" and s.artefacts["fria"].needs_review
    assert build_payload(s, "decision_focus")["asset"]["fria_status"] == "needs_review"


def test_approved_document_needs_review_when_prefilled_answer_changes(svc, make_system, uw):
    sid = make_system(uw).id
    _approve_doc(svc, sid, "ropa")
    s, _ = svc.record_answers(sid, {"purpose": "Et helt nyt formål"})
    assert s.artefacts["ropa"].needs_review


def test_approval_before_spec_012_adopts_current_basis(svc, make_system, uw):
    sid = make_system(uw).id
    s = _approve_dpia(svc, sid)
    s.dpia.approved_basis = None          # godkendt før specs/012
    svc.store.save(s, "test", "migration", {})
    s = svc.reclassify(sid)
    assert s.dpia.approved_basis and not s.dpia.needs_review


# ---------------------------------------------------------------- FR-2 forældede vurderinger (R3-02)
def test_milestone_makes_stored_assessment_stale(svc, make_system, uw):
    s = make_system(uw)
    s.classification = classify(s.answer_values(), as_of="2027-12-01")
    s.obligations = derive(s.classification, s.obligations)
    st = lifecycle.assessment(s, today="2027-12-03")
    assert not st["current"] and any("gælder nu" in r for r in st["reasons"])
    assert lifecycle.assessment(s, today="2027-12-01")["current"]


def test_rule_version_change_makes_assessment_stale(svc, make_system, uw):
    s = make_system(uw)
    s.classification.rule_version = "000000000000"
    st = lifecycle.assessment(s)
    assert not st["current"] and any("regelversion" in r for r in st["reasons"])


def test_stale_assessment_blocks_sync_until_reassessed(svc, make_system, uw):
    s = make_system(uw)
    for qid, a in s.answers.items():
        a.confirmed = True
    s.classification.rule_version = "000000000000"
    svc.store.save(s, "test", "simuleret gammel vurdering", {})
    r = sync(svc.store, s.id, "aris", apply=True, connector=None)
    assert r.action == "failed" and "forældet" in r.message
    done = svc.reassess()
    assert [d["id"] for d in done] == [s.id]
    assert "classification.reassessed" in [e["action"] for e in svc.store.events(s.id)]
    assert svc.reassess() == []          # idempotent: kun forældede systemer genberegnes
    assert lifecycle.assessment(svc.store.get(s.id))["current"]


def test_reassess_skips_archived_systems(svc, make_system, uw):
    s = make_system(uw)
    s.classification.rule_version = "000000000000"
    svc.store.save(s, "test", "x", {})
    svc.archive(s.id, "Udfaset")
    assert svc.reassess() == []


def test_only_date_change_is_not_stale(svc, make_system, chat):
    s = make_system(chat)
    s.classification.as_of = "2026-01-01"
    assert lifecycle.assessment(s)["current"]


def test_reassess_api_route(client=None):
    from ai_governance.web.api import _ROUTES
    assert any(m == "POST" and rx.pattern == "^/api/reassess$" for m, rx, _ in _ROUTES)


# ---------------------------------------------------------------- FR-3 art. 111(2) (R3-03)
def _legacy(uw, **over):
    return uw | {"lifecycle_stage": "production", "placed_on_market_date": "2025-03-01",
                 "significant_change_after_cutoff": "no"} | over


def test_pilot_used_only_for_testing_is_not_put_into_service(uw):
    c = classify(_legacy(uw, lifecycle_stage="pilot", pilot_real_use="no"), as_of="2026-12-13")
    assert c.facts["ai_act.art111_2_status"] == "not_claimed" and not c.facts["ai_act.legacy_111_2"]


def test_pilot_with_unknown_real_use_asks(uw):
    c = classify(_legacy(uw, lifecycle_stage="pilot"), as_of="2026-12-13")
    assert c.facts["ai_act.art111_2_status"] == "not_claimed" and c.status == "pending_answers"


def test_pilot_on_real_cases_can_claim(uw):
    c = classify(_legacy(uw, lifecycle_stage="pilot", pilot_real_use="yes"), as_of="2026-12-13")
    assert c.facts["ai_act.art111_2_status"] == "claimed"


def test_planned_future_date_is_not_put_into_service(uw):
    c = classify(_legacy(uw, placed_on_market_date="2027-11-30"), as_of="2026-12-13")
    assert c.facts["ai_act.art111_2_status"] == "not_claimed"
    assert any("planlagt" in p for p in c.open_points)
    later = classify(_legacy(uw, placed_on_market_date="2027-11-30"), as_of="2027-12-01")
    assert later.facts["ai_act.art111_2_status"] == "claimed"


def test_claimed_transitional_rule_does_not_exempt_until_legal_confirms(uw):
    c = classify(_legacy(uw), as_of="2028-01-01")
    assert not c.facts["ai_act.legacy_111_2"] and "aia_111_2" in {i.id for i in c.issues}
    assert {o.requirement_id: o.applicability for o in derive(c)}["AIA-ART9"] == "current"


def test_art111_2_decision_via_service_and_lapse(svc, make_system, uw):
    s = make_system(_legacy(uw))
    assert s.classification.facts["ai_act.art111_2_status"] == "claimed"
    s = svc.record_decision(s.id, "art111_2", "confirmed", "Datoen er dokumenteret i change-loggen")
    assert s.classification.facts["ai_act.legacy_111_2"] is True
    s, _ = svc.record_answers(s.id, {"placed_on_market_date": "2025-06-01"})
    assert s.classification.facts["ai_act.art111_2_status"] == "claimed"
    assert "art111_2_decision_stale" in {i.id for i in s.classification.issues}


def test_art111_2_decision_refused_without_claim(svc, make_system, uw):
    s = make_system(uw)
    with pytest.raises(ValueError, match="111"):
        svc.record_decision(s.id, "art111_2", "confirmed", "x")


# ---------------------------------------------------------------- FR-4 DPO (R3-04)
def test_dpia_cannot_go_to_dpo_review_without_dpo_name(svc, make_system, uw):
    sid = make_system(uw).id
    svc.create_dpia(sid)
    with pytest.raises(ValueError, match="DPO'ens navn"):
        svc.set_dpia_status(sid, "dpo_review")


def test_dpo_cannot_approve_with_differently_spaced_name(store, uw, load_example):
    svc = GovernanceService(store, actor="  dorte   DPO ")
    s = svc.create(); svc.record_answers(s.id, uw, source="import")
    with pytest.raises(ValueError, match="godkender ikke"):
        _approve_dpia(svc, s.id, dpo="Dorte DPO")


def test_dpo_cannot_record_controller_dpia_decision(store, load_example):
    svc = GovernanceService(store, actor="Dorte DPO")
    s = svc.create(); svc.record_answers(s.id, load_example("levetidsmodel.yaml"), source="import")
    with pytest.raises(ValueError, match="navnet"):
        svc.record_decision(s.id, "dpia_screening", "no_high_risk", "x", dpo_advice="ok")
    with pytest.raises(ValueError, match="træffer ikke"):
        svc.record_decision(s.id, "dpia_screening", "no_high_risk", "x", dpo_advice="ok", dpo_name="dorte dpo")


# ---------------------------------------------------------------- FR-5 konsistenstjek (R3-05)
def test_chat_without_interaction_is_inconsistent_and_keeps_art50(chat):
    c = classify(chat | {"interacts_with_persons": False, "generates_content": False})
    assert c.status == "inconsistent" and c.facts["ai_act.transparency_obligation"]
    assert c.facts["ai_act.risk_class"] == "limited"


def test_underwriting_without_health_data_is_inconsistent(uw):
    c = classify(uw | {"special_categories": False})
    assert c.status == "inconsistent" and c.facts["gdpr.special_categories"]


def test_underwriting_without_significant_effect_is_inconsistent(uw):
    c = classify(uw | {"legal_or_similar_effect": False})
    assert c.status == "inconsistent"
    assert "prevents_rights" in c.facts["gdpr.dpia_criteria"]


def test_claims_without_personal_data_is_inconsistent_via_service(svc, make_system, load_example):
    a = load_example("tae-sagsbehandling.yaml") | {"personal_data": False}
    s = make_system(a)
    assert s.classification.status == "inconsistent" and s.classification.facts["gdpr.personal_data"]


def test_examples_are_not_inconsistent(load_example):
    for name in ("tae-helbredsvurdering.yaml", "tae-sagsbehandling.yaml", "pensionsraadgiver-chat.yaml", "levetidsmodel.yaml"):
        assert classify(load_example(name)).status != "inconsistent", name


def test_today_is_default_as_of(uw):
    assert classify(uw).as_of == date.today().isoformat()
