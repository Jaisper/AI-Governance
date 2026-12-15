"""specs/013 – børn, GDPR-brud og -krav, normativ regelversion, art. 49(2) og fravalg af formodet DPIA (R3-06..R3-10)."""
import json
import shutil
from pathlib import Path

import pytest

from ai_governance import knowledge
from ai_governance.classification import classify
from ai_governance.dpia import proposed_risks
from ai_governance.incidents import duties
from ai_governance.obligations import derive

DPO = {"dpo_advice": "Enig i vurderingen af risikoen", "dpo_name": "Dorte DPO"}


def ids(c):
    return {o.requirement_id for o in derive(c)}


@pytest.fixture
def life(load_example):
    return load_example("levetidsmodel.yaml")


@pytest.fixture
def chat(load_example):
    return load_example("pensionsraadgiver-chat.yaml")


@pytest.fixture
def uw(load_example):
    return load_example("tae-helbredsvurdering.yaml")


# ---------------------------------------------------------------- R3-06 børn
def test_minors_are_vulnerable_subjects(life):
    assert "vulnerable_subjects" not in classify(life).facts["gdpr.dpia_criteria"]
    c = classify(life | {"minors_affected": "yes"})
    assert c.facts["subjects.minors"] is True
    assert "vulnerable_subjects" in c.facts["gdpr.dpia_criteria"]
    assert c.facts["gdpr.dpia_assessment"] == "presumed_required"


def test_unknown_minors_is_assumed_with_open_point(chat):
    c = classify(chat | {"minors_affected": "unknown"})
    assert c.facts["subjects.minors"] is True
    assert any("minors_affected" in p for p in c.open_points)


def test_minors_question_only_where_relevant():
    q = knowledge.questionnaire().by_id()["minors_affected"]
    assert q.required and set(q.options) == {"yes", "no", "unknown"}
    c = classify({"personal_data": False, "affects_natural_persons": False})
    assert c.facts["subjects.minors"] is False


def test_minors_risk_is_proposed(svc, make_system, life):
    s = make_system(life | {"minors_affected": "yes"})
    assert "minors" in {r.id for r in proposed_risks(s)}
    s = make_system(life)
    assert "minors" not in {r.id for r in proposed_risks(s)}


def test_provider_of_high_risk_must_consider_minors(uw):
    assert "AIA-ART9-9" not in ids(classify(uw))
    c = classify(uw | {"minors_affected": "yes"})
    assert c.facts["ai_act.is_provider"] and c.facts["ai_act.risk_class"] == "high"
    assert "AIA-ART9-9" in ids(c)


# ---------------------------------------------------------------- R3-07 GDPR-brud og krav
def test_gdpr_requirements_apply_with_personal_data(chat):
    got = ids(classify(chat))
    assert {"GDPR-ART13-14", "GDPR-ART25", "GDPR-ART32", "GDPR-ART33-34"} <= got
    none = ids(classify({"personal_data": False}))
    assert not {"GDPR-ART13-14", "GDPR-ART25", "GDPR-ART32", "GDPR-ART33-34"} & none


def test_new_gdpr_requirements_are_binding_and_not_claimed_verified():
    """specs/014 FR-1 (R4-02): kravene blev tilføjet uden kontrol mod primærkilden – det skal fremgå."""
    reqs = {r.id: r for r in knowledge.requirements()}
    for rid in ("GDPR-ART13-14", "GDPR-ART25", "GDPR-ART32", "GDPR-ART33-34", "AIA-ART9-9"):
        assert reqs[rid].source_type == "binding_eu" and reqs[rid].verification == "unverified", rid
        assert reqs[rid].verified_on is None and "Ikke kontrolleret" in reqs[rid].verification_note


def test_incident_duties_include_gdpr_breach_track(uw):
    d = duties(classify(uw))
    got = {x["id"]: x for x in d["duties"]}
    assert d["gdpr_breach"] is True
    assert got["gdpr_notify_authority"]["deadline_hours"] == 72
    assert "gdpr_assess_breach" in got and "gdpr_notify_subjects" not in got
    assert "gdpr_notify_subjects" in {x["id"] for x in duties(classify(uw), gdpr_high_risk=True)["duties"]}
    # Også når hændelsen ikke er alvorlig efter AI Act
    assert "gdpr_notify_authority" in {x["id"] for x in duties(classify(uw), serious=False)["duties"]}


def test_no_gdpr_track_without_personal_data():
    d = duties(classify({"personal_data": False}))
    assert d["gdpr_breach"] is False and not any(x["id"].startswith("gdpr_") for x in d["duties"])


def test_servicenow_gets_gdpr_breach_track():
    sn = knowledge.data_ownership()["servicenow"]["fields"]
    assert sn["u_ai_gdpr_breach_track"] == "facts.gdpr.personal_data"


# ---------------------------------------------------------------- R3-08 normativ regelversion
@pytest.fixture
def kb_copy(tmp_path, monkeypatch):
    dst = tmp_path / "knowledge"
    shutil.copytree(knowledge.knowledge_dir(), dst)
    return dst


def _edit(path: Path, old: str, new: str):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_help_text_edit_keeps_rule_version(kb_copy):
    before = knowledge.rule_version_of(kb_copy)
    q = kb_copy / "intake" / "questionnaire.yaml"
    _edit(q, "Vælg alle grupper", "Vælg venligst alle grupper")
    _edit(kb_copy / "regulations" / "gdpr.yaml", "Databehandleraftale", "Databehandleraftalen")
    (kb_copy / "rules" / "incidents.yaml").write_text(
        "# ny kommentar\n" + (kb_copy / "rules" / "incidents.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    assert knowledge.rule_version_of(kb_copy) == before


@pytest.mark.parametrize("file,old,new", [
    ("gdpr/dpia.yaml", "threshold: 2", "threshold: 3"),
    ("regulations/gdpr.yaml", 'applies_from: "2018-05-25"', 'applies_from: "2018-05-26"'),
    ("intake/questionnaire.yaml", "      third_parties: Tredjeparter", "      others: Andre\n      third_parties: Tredjeparter"),
])
def test_rule_change_changes_rule_version(kb_copy, file, old, new):
    before = knowledge.rule_version_of(kb_copy)
    _edit(kb_copy / file, old, new)
    assert knowledge.rule_version_of(kb_copy) != before


def test_changelog_names_current_rule_version():
    log = (knowledge.knowledge_dir() / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"`{knowledge.rule_version()}`" in log, "Tilføj den nye regelversion i knowledge/CHANGELOG.md"


# ---------------------------------------------------------------- R3-10 fravalg af formodet DPIA
def test_opting_out_of_presumed_dpia_needs_rationale_per_criterion(svc, make_system, life):
    s = make_system(life | {"minors_affected": "yes"})
    assert s.classification.facts["gdpr.dpia_assessment"] == "presumed_required"
    with pytest.raises(ValueError, match="hvert opfyldt kriterium") as exc:
        svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", **DPO)
    assert "Sårbare registrerede" in str(exc.value)
    with pytest.raises(ValueError, match="Sårbare registrerede"):
        svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", **DPO,
                            criteria_rationale={"large_scale": "Kun aggregerede tabeller", "vulnerable_subjects": "  "})
    rat = {"large_scale": "Kun aggregerede tabeller", "vulnerable_subjects": "Børn indgår kun som antal",
           "unrelated": "ignoreres"}
    s = svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", **DPO, criteria_rationale=rat)
    dec = s.decisions["dpia_screening"]
    assert dec.criteria_rationale == {"large_scale": "Kun aggregerede tabeller", "vulnerable_subjects": "Børn indgår kun som antal"}
    assert s.classification.facts["gdpr.dpia_status"] == "decided_not_required"
    assert any("fraviger EDPB's formodning" in r.reason for r in s.classification.rationale if r.fact == "gdpr.dpia_required")
    ev = list(svc.store.events(s.id))[-1]
    assert json.loads(ev["payload"])["criteria_rationale"]["vulnerable_subjects"] == "Børn indgår kun som antal"


def test_choosing_dpia_needs_no_criteria_rationale(svc, make_system, life):
    s = make_system(life | {"minors_affected": "yes"})
    s = svc.record_decision(s.id, "dpia_screening", "dpia_required", "Forsigtighed – vi laver en fuld DPIA", **DPO)
    assert s.decisions["dpia_screening"].criteria_rationale == {}


def test_judgement_required_opt_out_has_no_criteria_requirement(svc, make_system, life):
    s = make_system(life)
    assert s.classification.facts["gdpr.dpia_assessment"] == "judgement_required"
    s = svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", **DPO)
    assert s.classification.facts["gdpr.dpia_status"] == "decided_not_required"


def test_api_passes_criteria_rationale(svc, make_system, life):
    from ai_governance.web.api import GovernanceApi, dispatch
    s = make_system(life | {"minors_affected": "yes"})
    api = GovernanceApi(svc.store)
    body = {"outcome": "no_high_risk", "rationale": "Kun aggregerede tal – ingen enkeltpersoner", **DPO,
            "criteria_rationale": {"large_scale": "Kun aggregerede tabeller", "vulnerable_subjects": "Børn indgår kun som antal"}}
    st, data = dispatch(api, "POST", f"/api/systems/{s.id}/decisions/dpia_screening", body, "u1")
    assert st == 200, data
    assert data["classification"]["facts"]["gdpr.dpia_status"] == "decided_not_required"
    st, data = dispatch(api, "POST", f"/api/systems/{s.id}/decisions/dpia_screening",
                        body | {"criteria_rationale": "ikke et objekt"}, "u1")
    assert st == 400 and "hvert opfyldt kriterium" in data["detail"]


def test_dpia_document_and_dossier_show_criteria_rationale(svc, make_system, life):
    from ai_governance import dpia as dpia_mod, report
    s = make_system(life | {"minors_affected": "yes"})
    s = svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", **DPO,
                            criteria_rationale={"large_scale": "Aggregerede tabeller", "vulnerable_subjects": "Børn indgår kun som antal"})
    s = svc.create_dpia(s.id) if hasattr(svc, "create_dpia") else s
    s = svc.store.get(s.id)
    assert "Børn indgår kun som antal" in report.render(s)
    assert "Sårbare registrerede: Børn indgår kun som antal" in dpia_mod.render(s)


# ---------------------------------------------------------------- specs/021 F8 ukendte afgørende svar
def _without_breach(life):
    return {k: v for k, v in life.items() if k != "breach_physical_harm"}


def test_no_high_risk_refused_while_decisive_answers_unknown(svc, make_system, life):
    s = make_system(_without_breach(life))
    assert s.classification.facts["gdpr.dpia_basis"]["unknown"] == ["breach_physical_harm"]
    with pytest.raises(ValueError, match="ikke besvaret") as exc:
        svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", **DPO)
    assert "helbred eller sikkerhed" in str(exc.value)  # spørgsmålets tekst, ikke kun id'et
    assert "dpia_screening" not in svc.store.get(s.id).decisions
    # Det forsigtige udfald kan stadig vælges
    s = svc.record_decision(s.id, "dpia_screening", "dpia_required", "Forsigtighed – vi laver en fuld DPIA", **DPO)
    assert s.classification.facts["gdpr.dpia_status"] == "decided_required"


def test_stored_no_high_risk_with_unknown_answers_is_not_relied_on(life):
    """En beslutning gemt før specs/021 – grundlaget passer, men et afgørende svar er ukendt."""
    from ai_governance.models import Decision
    answers = _without_breach(life)
    basis = classify(answers).facts["gdpr.dpia_basis"]
    dec = Decision(kind="dpia_screening", outcome="no_high_risk", rationale="Gammel beslutning", decided_by="x",
                   basis=basis, dpo_advice="Enig", dpo_name="Dorte DPO")
    c = classify(answers, {"dpia_screening": dec})
    assert c.facts["gdpr.dpia_status"] == "pending_controller_decision"
    issue = next(i for i in c.issues if i.id == "dpia_decision_unknown_answers")
    assert "helbred eller sikkerhed" in issue.message and issue.kind == "legal_review"
    assert c.status != "complete"
    assert not any(i.id == "dpia_decision_stale" for i in c.issues)
    # Besvares spørgsmålet, gælder en ny beslutning på det fulde grundlag
    full = classify(life).facts["gdpr.dpia_basis"]
    c = classify(life, {"dpia_screening": dec.model_copy(update={"basis": full})})
    assert c.facts["gdpr.dpia_status"] == "decided_not_required"


# ---------------------------------------------------------------- specs/021 F3 art. 9 og art. 10 adskilt
_AML = dict(system_name="X", techniques=["machine_learning"], technology_maturity="established", sourcing="in_house",
            prohibited_practices=["none"], interacts_with_persons=False, generates_content=False, external_services=False,
            hosting="on_prem", supports_critical_function="no", personal_data=True, data_subjects=["customers"],
            data_subject_count="small", share_of_customer_base="small", processing_duration="recurring", data_combination=False,
            location_data=False, breach_physical_harm=False, minors_affected="no", use_cases=["aml_monitoring"],
            special_categories=True, special_data_types=["criminal"], affects_natural_persons=True,
            decision_role="fully_automated", legal_or_similar_effect=True, profiling=True, evaluation_systematic=True)


def test_criminal_data_only_is_not_art9():
    c = classify(_AML)
    f = c.facts
    assert f["gdpr.special_categories"] is True        # WP248 kriterium 4 og art. 35(3)(b) omfatter art. 10
    assert f["gdpr.art9_data"] is False and f["gdpr.criminal_data"] is True
    assert "sensitive_data" in f["gdpr.dpia_criteria"]
    assert not any(i.id == "art22_4" for i in c.issues)  # art. 22(4) gælder kun art. 9(1)
    assert {"GDPR-ART10"} <= ids(c) and not {"GDPR-ART22-4", "PEN-HEALTH-DATA"} & ids(c)
    # Datatilsynets liste pkt. 7 ("særlige kategorier") udløses ikke af art. 10-oplysninger alene
    assert "dk7_vulnerable_or_sensitive_automated" not in f["gdpr.dpia_national_basis"]
    q = knowledge.questionnaire().by_id()
    from ai_governance.conditions import evaluate
    assert not evaluate(q["art9_basis"].when, _AML) and evaluate(q["art10_basis"].when, _AML)


def test_art10_basis_unknown_needs_legal_review():
    c = classify(_AML)
    assert any("art10_basis" in p for p in c.open_points)
    c = classify(_AML | {"art10_basis": ["unknown"]})
    assert any(i.id == "art10_basis" and i.kind == "legal_review" for i in c.issues)
    c = classify(_AML | {"art10_basis": ["special_law"]})
    assert c.facts["gdpr.art10_basis"] == ["special_law"]
    assert not any("art10_basis" in p for p in c.open_points)


def test_art9_still_applies_with_health_or_unknown_types(uw):
    c = classify(uw | {"decision_role": "fully_automated"})
    assert c.facts["gdpr.art9_data"] is True and c.facts["gdpr.criminal_data"] is False
    assert any(i.id == "art22_4" for i in c.issues)
    # Typerne ikke oplyst → art. 9 antages (konservativt)
    c = classify({k: v for k, v in uw.items() if k != "special_data_types"})
    assert c.facts["gdpr.art9_data"] is True
    # Begge typer → begge regelsæt
    both = classify(_AML | {"special_data_types": ["criminal", "health"]})
    assert both.facts["gdpr.art9_data"] is True and both.facts["gdpr.criminal_data"] is True
    assert {"GDPR-ART10", "GDPR-ART22-4"} <= ids(both)


def test_ropa_category_names_criminal_data(make_system):
    from ai_governance import artefacts
    cats = artefacts.create(make_system(_AML), "ropa").sections["data"]
    assert cats == "Almindelige personoplysninger og oplysninger om strafbare forhold (art. 10)"


# ---------------------------------------------------------------- specs/021 F1 antagelser i hårde DPIA-grundlag
def test_unanswered_registration_is_required_pending_answers():
    c = classify({"personal_data": True})
    f = c.facts
    assert f["gdpr.dpia_assessment"] == "required" and f["gdpr.dpia_required"] is True
    assert f["gdpr.dpia_status"] == "required_pending_answers"
    assert set(f["gdpr.dpia_assumed_basis"]) == set(f["gdpr.dpia_mandatory_basis"]) | set(f["gdpr.dpia_national_basis"])
    reason = next(r.reason for r in c.rationale if r.fact == "gdpr.dpia_required")
    assert reason.startswith("DPIA påkrævet, indtil spørgsmålene er besvaret") and "antaget" in reason
    assert "Hvor mange personer drejer det sig om" in reason           # det spørgsmål, der alene kan fjerne et grundlag
    issue = next(i for i in c.issues if i.id == "dpia_required_assumed")
    assert issue.kind == "missing_answer" and c.status == "pending_answers"


def test_firm_basis_is_not_marked_assumed(uw):
    c = classify(uw)
    f = c.facts
    assert f["gdpr.dpia_status"] == "required" and f["gdpr.dpia_assumed_basis"] == []
    assert not any(i.id == "dpia_required_assumed" for i in c.issues)


def test_partly_assumed_basis_stays_required():
    """Brud med fysisk skade (pkt. 8) er sikkert; pkt. 5 hviler på et ubesvaret spørgsmål om virkning."""
    base = {"personal_data": True, "special_categories": False, "minors_affected": "no", "data_subject_count": "small",
            "share_of_customer_base": "small", "affects_natural_persons": True, "decision_role": "fully_automated",
            "data_combination": False, "location_data": False, "breach_physical_harm": True, "use_cases": ["other"],
            "technology_maturity": "established"}
    c = classify(base)
    f = c.facts
    assert "dk8_physical_harm" in f["gdpr.dpia_national_basis"] and "dk5_automated_access" in f["gdpr.dpia_national_basis"]
    assert f["gdpr.dpia_assumed_basis"] == ["dk5_automated_access"]
    assert f["gdpr.dpia_status"] == "required"
    assert any(i.id == "dpia_required_assumed" for i in c.issues)
    # Besvares spørgsmålet, er der ingen antagelser tilbage
    c = classify(base | {"legal_or_similar_effect": False})
    assert c.facts["gdpr.dpia_assumed_basis"] == [] and c.facts["gdpr.dpia_national_basis"] == ["dk8_physical_harm"]


def test_inherent_profiling_is_not_assumed_away():
    """Indbygget profilering (F4) er ikke en antagelse – et ubesvaret profileringsspørgsmål ændrer det ikke."""
    from ai_governance import dpia
    rules = knowledge.dpia_rules()
    a = next(x for x in rules["assumptions"] if x["answer"] == "profiling")
    facts2, _ = dpia._benign({"ai_act.profiling_effective": True, "gdpr.inherent_profiling": True}, {}, [a])
    assert facts2["ai_act.profiling_effective"] is True


# ---------------------------------------------------------------- specs/021 F5/F6
def test_screening_uses_same_answers_as_classification(svc, make_system, uw):
    """F5: modstridende svar (tegning, men »påvirker ikke personer«) – screening og klassifikation er enige."""
    from ai_governance.dpia import answers_for, screening_for
    s = make_system(uw | {"affects_natural_persons": False})
    f = s.classification.facts
    sc = screening_for(s)
    assert answers_for(s)["affects_natural_persons"] is True
    assert sc["assessment"] == f["gdpr.dpia_assessment"]
    assert sc["met"] == f["gdpr.dpia_criteria"]
    assert sc["mandatory_basis"] == f["gdpr.dpia_mandatory_basis"]
    assert sc["national_basis"] == f["gdpr.dpia_national_basis"]


def test_screening_ignores_stale_answers(svc, make_system, life):
    """F5: svar på spørgsmål, der ikke længere er relevante, indgår ikke i screeningen."""
    from ai_governance.dpia import answers_for
    from ai_governance.intake.engine import stale_answers
    s = make_system(life)
    s.answers["vendor_name_not_a_question"] = s.answers["system_name"]
    assert "vendor_name_not_a_question" in stale_answers(s)
    assert "vendor_name_not_a_question" not in answers_for(s)


def _screening_answer_refs():
    import re
    text = (knowledge.knowledge_dir() / "gdpr" / "dpia.yaml").read_text(encoding="utf-8")
    return set(re.findall(r"\banswers\.(\w+)", text))


def test_every_screening_answer_is_decisive_or_exempt():
    """F6: alle svar, screeningen bygger på, er afgørende – eller undtaget med en begrundelse."""
    rules = knowledge.dpia_rules()
    decisive, exempt = set(rules["decisive_answers"]), rules["not_decisive"]
    assert not decisive & set(exempt)
    assert all(str(why).strip() for why in exempt.values())
    assert _screening_answer_refs() <= decisive | set(exempt)
    qids = set(knowledge.questionnaire().by_id())
    assert decisive | set(exempt) <= qids


def test_answers_behind_screening_facts_are_decisive():
    """F6: svarene bag de fakta, screeningen bruger (art. 9, børn, profilering, afgørelser), er afgørende."""
    decisive = set(knowledge.dpia_rules()["decisive_answers"])
    assert {"special_categories", "special_data_types", "minors_affected", "profiling", "output_determining",
            "decision_role", "legal_or_similar_effect", "affects_natural_persons"} <= decisive


def test_unknown_special_data_types_blocks_not_indicated(life):
    """F6: følsomme oplysninger ja, men typerne ubesvaret – screeningen kan ikke være »ikke indikeret«."""
    a = life | {"special_categories": True}
    a.pop("special_data_types", None)
    c = classify(a)
    assert "special_data_types" in c.facts["gdpr.dpia_basis"]["unknown"]
    assert c.facts["gdpr.dpia_assessment"] != "not_indicated"
