"""Regressionstests for revisionens fase 0 (specs/009-revisionsfund-fase0)."""
from ai_governance.classification import classify
from ai_governance.obligations import derive
from ai_governance.sync import sync

BASE = dict(
    techniques=["machine_learning"], sourcing="purchased", external_services=True, vendor="V",
    modifies_purchased_system=False, markets_under_own_name=False, uses_gpai=False, prohibited_practices=["none"],
    use_cases=["other"], key_function="none", affects_natural_persons=True, decision_role="decision_support",
    legal_or_similar_effect=False, profiling=False, interacts_with_persons=False, generates_content=False,
    personal_data=True, special_categories=False, data_subjects=["customers"], data_subject_count="medium",
    data_combination=False, supports_critical_function="no", hosting="eu_cloud",
)


def c(**over):
    return classify({k: v for k, v in {**BASE, **over}.items() if v is not None})


def reqs(cl):
    return {o.requirement_id for o in derive(cl)}


# ---- F-01: indbygget profilering ved tegning (bilag III 5(c))
def test_a01_underwriting_cannot_be_derogated_by_answering_no_profiling():
    cl = c(use_cases=["underwriting_life_health"], insurance_lines=["health"], annex_iii_derogation=["preparatory"],
           profiling=False, provider_art6_4=True, genetic_family_history=False)
    assert cl.facts["ai_act.risk_class"] == "high"
    assert cl.facts["ai_act.art6_3_derogation"] is False
    assert cl.facts["ai_act.inherent_profiling"] is True
    assert any("tilsidesat" in p for p in cl.open_points)
    assert "AIA-ART27" in reqs(cl)


def test_inherent_profiling_also_for_hr():
    cl = c(use_cases=["recruitment_hr"], annex_iii_derogation=["narrow_procedural"], profiling=False, provider_art6_4=True)
    assert cl.facts["ai_act.risk_class"] == "high"


# ---- F-02: undtagelsen er udbyderens
# specs/011 (R2-02): undtagelsen kræver et fuldstændigt grundlag og en dokumenteret godkendelse fra Legal/Compliance.
# Testene antog før, at svaret alene var nok. De bruger nu beslutningsflowet.
DEROG = dict(use_cases=["emotion_recognition"], annex_iii_derogation=["preparatory"], profiling=False,
             modifies_purchased_system="none", art6_3_material_influence="no",
             art6_3_no_significant_risk="Output er et forberedende udtræk, som en medarbejder vurderer selvstændigt.")


def _approve(cl):
    from ai_governance.models import Decision
    return {"art6_3": Decision(kind="art6_3", outcome="approved", rationale="Godkendt", decided_by="legal",
                               basis=cl.facts["ai_act.art6_3_basis"], reference="EU-DB-1")}


def test_deployer_needs_provider_art6_4_documentation():
    without = c(**DEROG)
    assert without.facts["ai_act.risk_class"] == "high"
    assert any("leverandørens dokumenterede vurdering" in p for p in without.open_points)
    doc = {**DEROG, "provider_art6_4_ref": "Leverandørens vurdering v2", "provider_eu_db_ref": "EU-DB-123"}
    with_doc = c(**doc)
    assert with_doc.facts["ai_act.art6_3_status"] == "claimed" and with_doc.facts["ai_act.risk_class"] == "high"
    approved = classify({**BASE, **doc}, _approve(with_doc))
    assert approved.facts["ai_act.art6_3_derogation"] is True
    assert approved.facts["ai_act.risk_class"] in ("minimal", "limited")


def test_provider_may_derogate_on_own_assessment():
    cl = c(**{**DEROG, "sourcing": "in_house", "vendor": None, "modifies_purchased_system": None})
    assert cl.facts["ai_act.is_provider"] is True and cl.facts["ai_act.art6_3_status"] == "claimed"
    ok = classify({k: v for k, v in {**BASE, **DEROG, "sourcing": "in_house", "modifies_purchased_system": None}.items()
                   if v is not None and k != "vendor"}, _approve(cl))
    assert ok.facts["ai_act.art6_3_derogation"] is True


# ---- F-03: krydstjek mod art. 5
def test_a03_emotion_recognition_on_employees_is_prohibited():
    cl = c(use_cases=["emotion_recognition", "employee_monitoring"], data_subjects=["employees"],
           annex_iii_derogation=["none"], profiling=True)
    assert cl.facts["ai_act.risk_class"] == "prohibited"
    assert "5(1)(f)" in next(r.reference for r in cl.rationale if r.fact == "ai_act.risk_class")
    assert "AIA-ART5" in reqs(cl)


def test_emotion_recognition_medical_safety_exception_is_high_with_open_point():
    cl = c(use_cases=["emotion_recognition"], data_subjects=["employees"], emotion_medical_safety=True,
           annex_iii_derogation=["none"], profiling=True)
    assert cl.facts["ai_act.risk_class"] == "high"
    assert any("medicinske eller sikkerhedsmæssige" in p for p in cl.open_points)


def test_emotion_recognition_on_customers_is_not_prohibited():
    cl = c(use_cases=["emotion_recognition"], annex_iii_derogation=["none"], profiling=True)
    assert cl.facts["ai_act.risk_class"] == "high"


# ---- F-04: ingen tavse grønne standardsvar
def test_a04_empty_registration_is_undetermined_and_conservative():
    cl = classify({"system_name": "X"})
    f = cl.facts
    assert f["ai_act.risk_class"] == "undetermined"
    assert cl.governance_tier == 1
    assert f["gdpr.personal_data"] is True and f["gdpr.special_categories"] is True
    assert f["gdpr.art22"] is True and f["ai_act.transparency_obligation"] is True
    assert f["dora.third_party"] is True
    assert len(cl.open_points) >= 5


def test_a05_unanswered_personal_data_is_assumed():
    cl = c(use_cases=["underwriting_life_health"], insurance_lines=["death"], personal_data=None,
           special_categories=None, profiling=True, genetic_family_history=False)
    assert cl.facts["gdpr.personal_data"] is True
    assert cl.facts["gdpr.dpia_required"] is True
    assert "GDPR-ART35" in reqs(cl)


def test_unanswered_use_cases_with_ticked_prohibition_is_still_prohibited():
    cl = c(use_cases=None, prohibited_practices=["social_scoring"])
    assert cl.facts["ai_act.risk_class"] == "prohibited"


def test_answered_no_keeps_obligations_off():
    cl = c()
    assert cl.facts["gdpr.art22"] is False and cl.facts["ai_act.transparency_obligation"] is False
    assert cl.facts["ai_act.risk_class"] == "minimal"


def test_sync_refused_for_incomplete_registration(svc):
    s = svc.create()
    svc.record_answers(s.id, {"system_name": "Ufærdig"})
    r = sync(svc.store, s.id, "decision_focus", apply=True)
    assert r.action == "failed" and "ikke færdig" in r.message
    assert sync(svc.store, s.id, "decision_focus", apply=False).action == "dry_run"


def test_sync_refused_while_prefilled_answer_unconfirmed(svc, make_system, load_example):
    from ai_governance.connectors.base import Connector

    class Fake(Connector):
        def upsert(self, payload, external_id):
            return "X1"

    s = make_system(load_example("levetidsmodel.yaml"))
    assert sync(svc.store, s.id, "decision_focus", apply=True, connector=Fake()).action == "created"
    svc.record_answers(s.id, {"system_owner": "fra.servicenow"}, source="servicenow")
    assert sync(svc.store, s.id, "decision_focus", apply=True, connector=Fake()).action == "failed"


# ---- F-13: eksterne tjenester
def test_a11_in_house_system_calling_external_model_is_third_party():
    cl = c(sourcing="in_house", vendor="Modelleverandør", external_services=True, uses_gpai=True, develops_gpai=False,
           use_cases=["customer_chat"], interacts_with_persons=True)
    assert cl.facts["dora.third_party"] is True
    assert {"DORA-ART28", "GDPR-ART28"} <= reqs(cl)


def test_in_house_without_external_services_is_not_third_party():
    cl = c(sourcing="in_house", vendor=None, external_services=False)
    assert cl.facts["dora.third_party"] is False


def test_in_house_external_services_unanswered_is_assumed():
    cl = c(sourcing="in_house", vendor=None, external_services=None)
    assert cl.facts["dora.third_party"] is True
    assert any("external_services" in p for p in cl.open_points)


# ---- F-06: tidslinjen
def test_timeline_reflects_digital_omnibus_and_is_marked_for_verification():
    from ai_governance import knowledge
    ms = {m["date"]: m for m in knowledge.timeline()}
    # specs/011 (R2-03): datoen er verificeret i den konsoliderede tekst (art. 113(3)(c)) og ikke længere markeret
    assert "2027-12-02" in ms and not ms["2027-12-02"].get("verify")
    assert not any("bilag III" in m["event"] and m["date"] == "2026-08-02" for m in ms.values())


# ---- specs/021 F4: profilering efter GDPR art. 4(4) ud fra anvendelsen
_FRAUD = dict(use_cases=["fraud_detection"], personal_data=True, affects_natural_persons=True,
              legal_or_similar_effect=True, data_subject_count="large", decision_role="decision_support")


def test_fraud_detection_is_profiling_even_when_answered_no():
    cl = c(**_FRAUD, profiling=False)
    assert cl.facts["gdpr.inherent_profiling"] is True
    assert cl.facts["ai_act.profiling_effective"] is True
    assert any("tilsidesat" in p and "svindel" in p for p in cl.open_points)
    # Art. 35(3)(a) og Datatilsynets liste pkt. 6 kan ikke længere undgås ved at svare nej
    assert "art35_3a" in cl.facts["gdpr.dpia_mandatory_basis"]
    assert "dk6_large_scale_profiling" in cl.facts["gdpr.dpia_national_basis"]
    assert cl.facts["gdpr.dpia_assessment"] == "required"


def test_aml_monitoring_is_profiling_and_affects_persons():
    cl = c(use_cases=["aml_monitoring"], personal_data=True, affects_natural_persons=False)
    assert any(i.id == "individual_use_without_persons" for i in cl.issues)
    assert cl.facts["ai_act.profiling_effective"] is True


def test_presumed_profiling_when_unanswered_but_no_is_respected():
    base = dict(use_cases=["marketing"], personal_data=True, affects_natural_persons=True)
    assert c(**base, profiling=None).facts["ai_act.profiling_effective"] is True  # ubesvaret
    cl = c(**base, profiling=False)
    assert cl.facts["ai_act.profiling_effective"] is False
    assert "gdpr.inherent_profiling" not in cl.facts
    assert any("indebærer typisk profilering" in p for p in cl.open_points)


def test_gdpr_profiling_needs_persons_and_personal_data():
    assert c(use_cases=["marketing"], personal_data=True, affects_natural_persons=False).facts["ai_act.profiling_effective"] is False
    assert c(use_cases=["fraud_detection"], personal_data=False).facts.get("gdpr.inherent_profiling") is None
