"""Feature 006 – DPIA-screening og konsekvensanalyse."""
import pytest
from fastapi.testclient import TestClient

from ai_governance import knowledge
from ai_governance.classification import classify
from ai_governance.dpia import render, screen
from ai_governance.mapping import build_payload
from ai_governance.web.app import create_app


def facts(a):
    return classify(a).facts


# ---------------------------------------------------------------- screening
def test_underwriting_is_mandatory_dpia(load_example):
    f = facts(load_example("tae-helbredsvurdering.yaml"))
    assert f["gdpr.dpia_required"] is True
    assert {"art35_3a", "art35_3b"} <= set(f["gdpr.dpia_mandatory_basis"])
    # specs/011 (R2-04): højrisiko efter AI Act er ikke en art. 35(3)-grund, men intern politik – vises særskilt
    assert "ai_high_risk" not in f["gdpr.dpia_mandatory_basis"]
    assert "policy_high_risk_ai" in f["gdpr.dpia_policy_basis"]
    assert {"sensitive_data", "evaluation_scoring", "innovative_technology"} <= set(f["gdpr.dpia_criteria"])


def test_one_criterion_is_screening_only(make_system, load_example):
    s = make_system(load_example("pensionsraadgiver-chat.yaml") | {"data_subject_count": "small"})
    f = s.classification.facts
    assert f["gdpr.dpia_criteria"] == ["innovative_technology"]
    assert f["gdpr.dpia_required"] is False
    ids = {o.requirement_id for o in s.obligations}
    assert "GDPR-DPIA-SCREEN" in ids and "GDPR-ART35" not in ids


def test_two_criteria_trigger_dpia(load_example):
    f = facts(load_example("pensionsraadgiver-chat.yaml"))  # stort omfang + AI over for kunder
    assert f["gdpr.dpia_criteria"] == ["large_scale", "innovative_technology"]
    assert f["gdpr.dpia_required"] is True


def test_ai_without_individual_effect_is_not_new_technology(make_system, load_example):
    """Levetidsmodellen giver output på segmentniveau – kun 'stort omfang' tæller; screeningen dokumenteres."""
    s = make_system(load_example("levetidsmodel.yaml"))
    f = s.classification.facts
    assert f["gdpr.dpia_criteria"] == ["large_scale"]
    assert f["gdpr.dpia_required"] is False
    assert "GDPR-DPIA-SCREEN" in {o.requirement_id for o in s.obligations}


def test_unanswered_effect_counts_as_new_technology(load_example):
    # specs/011 (R2-07): kriterium 8 afhænger af teknologiens modenhed – en etableret model tæller ikke automatisk.
    # Uoplyst virkning og uoplyst modenhed behandles konservativt.
    a = load_example("levetidsmodel.yaml")
    a.pop("affects_natural_persons")
    assert "innovative_technology" not in facts(a)["gdpr.dpia_criteria"]
    a["technology_maturity"] = "unknown"
    assert "innovative_technology" in facts(a)["gdpr.dpia_criteria"]


def test_unknown_volume_is_conservative(load_example):
    a = load_example("levetidsmodel.yaml")
    a.pop("data_subject_count")
    c = classify(a)
    assert "large_scale" in c.facts["gdpr.dpia_criteria"]
    assert any("data_subject_count" in p for p in c.open_points)


def test_no_personal_data_no_dpia(load_example):
    a = load_example("levetidsmodel.yaml") | {"personal_data": False}
    assert facts(a)["gdpr.dpia_required"] is False


def test_rules_only_system_with_small_scale(load_example):
    a = load_example("pensionsraadgiver-chat.yaml") | {"techniques": ["rules_only"], "data_subject_count": "small"}
    assert facts(a)["gdpr.dpia_criteria"] == []


# specs/011 (R2-06): EDPB WP248 nævner medarbejdere som sårbare registrerede uden forbehold (ulige magtforhold).
# Den tidligere indsnævring til HR/overvågning havde ikke hjemmel i retningslinjerne og er fjernet.
@pytest.mark.parametrize("use_cases, vulnerable", [
    (["internal_productivity"], True),
    (["recruitment_hr"], True),
    (["employee_monitoring"], True),
])
def test_employees_are_vulnerable_subjects_per_wp248(load_example, use_cases, vulnerable):
    a = load_example("pensionsraadgiver-chat.yaml") | {"data_subjects": ["employees"], "use_cases": use_cases}
    assert ("vulnerable_subjects" in facts(a)["gdpr.dpia_criteria"]) is vulnerable


def test_sick_and_disabled_customers_are_vulnerable(load_example):
    a = load_example("pensionsraadgiver-chat.yaml") | {"data_subjects": ["customers"], "use_cases": ["claims_disability"]}
    assert "vulnerable_subjects" in facts(a)["gdpr.dpia_criteria"]


def test_screening_reference_and_criteria_count():
    rules = knowledge.dpia_rules()
    assert len(rules["criteria"]) == 9 and rules["threshold"] == 2
    assert all(c["reference"] for c in rules["criteria"] + rules["mandatory"])
    sc = screen({"gdpr.personal_data": True}, {})
    assert {c["id"] for c in sc["criteria"]} >= {"large_scale"}


# ---------------------------------------------------------------- dokument
def test_create_prefills_and_proposes_risks(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    d = svc.create_dpia(s.id).dpia
    assert d.id == f"DPIA-{s.id[4:]}" and d.status == "draft"
    assert "helbredserklæringen" in d.sections["description"]
    assert "tegningskonsulent" in d.sections["measures"]
    ids = {r.id for r in d.risks}
    assert {"discrimination", "wrong_decision", "health_breach", "automation_bias"} <= ids
    assert "hallucination" not in ids
    with pytest.raises(ValueError):
        svc.create_dpia(s.id)


def test_cannot_create_without_personal_data(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml") | {"personal_data": False})
    with pytest.raises(ValueError):
        svc.create_dpia(s.id)


def _complete(svc, sid):
    d = svc.store.get(sid).dpia
    # specs/011 (R2-09): foreslåede risici er ikke scoret – hver risiko skal vurderes aktivt
    risks = [r.model_dump() | {"likelihood": 2, "severity": 3, "residual_likelihood": 1, "residual_severity": 2}
             for r in d.risks]
    # specs/012 (R3-04): DPO'ens navn kræves, før DPIA'en sendes til DPO-vurdering
    svc.update_dpia(sid, {"sections": {"necessity": "AI er nødvendigt fordi …"}, "risks": risks, "dpo_name": "Dorte DPO",
                          "residual_high_risk": False, "residual_rationale": "Foranstaltningerne reducerer risiciene."})


def test_workflow_to_approval_sets_obligation(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    svc.create_dpia(s.id)
    with pytest.raises(ValueError, match="Nødvendighed"):
        svc.set_dpia_status(s.id, "dpo_review")
    _complete(svc, s.id)
    svc.set_dpia_status(s.id, "dpo_review")
    with pytest.raises(ValueError, match="DPO"):
        svc.set_dpia_status(s.id, "approved")
    svc.update_dpia(s.id, {"dpo_advice": "Kan godkendes med de beskrevne foranstaltninger.", "dpo_name": "Dorte DPO"})
    s2 = svc.set_dpia_status(s.id, "approved")
    assert s2.dpia.approved_by == svc.actor and s2.dpia.review_due
    assert {o.requirement_id: o.status for o in s2.obligations}["GDPR-ART35"] == "implemented"
    with pytest.raises(ValueError, match="godkendt"):
        svc.update_dpia(s.id, {"dpo_advice": "x"})
    svc.set_dpia_status(s.id, "draft", "Ny model")
    assert svc.store.get(s.id).dpia.approved_at is None
    actions = [e["action"] for e in svc.store.events(s.id)]
    assert actions.count("dpia.status") == 3 and "dpia.created" in actions
    assert svc.store.verify_audit_chain()[0]


def test_high_residual_requires_prior_consultation(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    svc.create_dpia(s.id)
    _complete(svc, s.id)
    d = svc.store.get(s.id).dpia
    risks = [r.model_dump() for r in d.risks]
    risks[0] |= {"residual_likelihood": 3, "residual_severity": 4}
    # specs/011 (R2-10): art. 36 udløses af den dataansvarliges vurdering af høj restrisiko – scoren advarer kun
    svc.update_dpia(s.id, {"risks": risks, "dpo_advice": "Høj restrisiko", "residual_high_risk": True,
                           "residual_rationale": "Diskriminationsrisikoen kan ikke reduceres tilstrækkeligt."})
    svc.set_dpia_status(s.id, "dpo_review")
    with pytest.raises(ValueError, match="art. 36"):
        svc.set_dpia_status(s.id, "approved")
    svc.update_dpia(s.id, {"prior_consultation": "Datatilsynet j.nr. 2026-0001"})
    svc.set_dpia_status(s.id, "approved")
    md = render(svc.store.get(s.id))
    assert "Datatilsynet j.nr. 2026-0001" in md and "FRIA" in md


def test_render_and_decision_focus_payload(svc, make_system, load_example):
    s = make_system(load_example("tae-sagsbehandling.yaml"))
    s = svc.create_dpia(s.id)
    md = render(s)
    for part in ("# DPIA: TAE-sagsassistent", "## Screening", "## 4. Risikovurdering", "Art. 35(7)(b)", "## 7. DPO'ens rådgivning"):
        assert part in md
    asset = build_payload(s, "decision_focus")["asset"]
    assert asset["dpia_status"] == "draft" and asset["dpia_id"] == s.dpia.id and asset["dpia_required"] is True
    assert "sections" not in str(asset)  # selve indholdet bliver i governance-store


def test_dpia_api(tmp_path, load_example):
    c = TestClient(create_app(str(tmp_path / "d.db")), headers={"X-Requested-With": "aigov"})
    sid = c.post("/api/systems").json()["system"]["id"]
    c.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("pensionsraadgiver-chat.yaml")})
    r = c.get(f"/api/systems/{sid}/dpia").json()
    assert r["dpia"] is None and r["screening"]["required"] is True
    assert c.get(f"/api/systems/{sid}/dpia.md").status_code == 404
    r = c.post(f"/api/systems/{sid}/dpia").json()
    assert "hallucination" in {x["id"] for x in r["dpia"]["risks"]}
    assert r["next"]["dpo_review"]  # mangler nødvendighed og restrisiko
    assert c.post(f"/api/systems/{sid}/dpia/status", json={"status": "approved"}).status_code == 400
    r = c.patch(f"/api/systems/{sid}/dpia", json={"sections": {"necessity": "Begrundet"}}).json()
    assert r["dpia"]["sections"]["necessity"] == "Begrundet"
    assert c.patch(f"/api/systems/{sid}/dpia", json={"sections": {"ukendt": "x"}}).status_code == 400
    assert c.get(f"/api/systems/{sid}/dpia.md").text.startswith("# DPIA: Pensionsassistent")
    assert c.get(f"/api/systems/{sid}").json()["system"]["dpia"]["status"] == "draft"
    c.post(f"/api/systems/{sid}/archive", json={"confirm": True, "reason": "test"})
    assert c.patch(f"/api/systems/{sid}/dpia", json={"dpo_advice": "x"}).status_code == 409
    assert c.get(f"/api/systems/{sid}/dpia").status_code == 200
