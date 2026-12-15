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
    assert "fysiske helbred" in str(exc.value)  # spørgsmålets tekst, ikke kun id'et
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
    assert "fysiske helbred" in issue.message and issue.kind == "legal_review"
    assert c.status != "complete"
    assert not any(i.id == "dpia_decision_stale" for i in c.issues)
    # Besvares spørgsmålet, gælder en ny beslutning på det fulde grundlag
    full = classify(life).facts["gdpr.dpia_basis"]
    c = classify(life, {"dpia_screening": dec.model_copy(update={"basis": full})})
    assert c.facts["gdpr.dpia_status"] == "decided_not_required"
