"""specs/014 – drift: verifikation, revisionsspor, migrering, DPO-identitet, fasttrack-dækning, hændelsespligter,
normativ regelversion, grænser for fritekst og meddelelser (R4-01..R4-09)."""
import shutil

import pytest
import yaml

from ai_governance import knowledge


# ---------------------------------------------------------------- R4-02 verifikation
def test_verification_is_explicit_on_every_requirement():
    for p in (knowledge.knowledge_dir() / "regulations").glob("*.yaml"):
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        if "requirements" not in doc:
            continue
        assert not knowledge.VERIFICATION_KEYS & set(doc.get("defaults") or {}), p.name
        for item in doc["requirements"]:
            assert "verification" in item, (p.name, item["id"])
            if item["verification"] == "verified_primary":
                assert item.get("verified_on") and item.get("verification_note"), item["id"]


def test_loader_refuses_verification_defaults(tmp_path, monkeypatch):
    kb = tmp_path / "knowledge"
    shutil.copytree(knowledge.knowledge_dir(), kb)
    g = kb / "regulations" / "gdpr.yaml"
    g.write_text(g.read_text(encoding="utf-8").replace("defaults:\n", "defaults:\n  verification: verified_primary\n", 1),
                 encoding="utf-8")
    monkeypatch.setenv("AIGOV_KNOWLEDGE_DIR", str(kb))
    knowledge.requirements.cache_clear()
    try:
        with pytest.raises(ValueError, match="defaults"):
            knowledge.requirements()
    finally:
        monkeypatch.delenv("AIGOV_KNOWLEDGE_DIR")
        knowledge.requirements.cache_clear()


# ---------------------------------------------------------------- R4-03 revisionsspor på tværs af processer
def _writer(db, k, n):
    from ai_governance.store import Store
    s = Store(db)
    for i in range(n):
        s.log(None, f"w{k}", "probe", {"i": i})


def test_audit_chain_stays_linear_with_concurrent_processes(tmp_path):
    import multiprocessing as mp
    from ai_governance.store import Store
    db = tmp_path / "mp.db"
    Store(db)
    ctx = mp.get_context("spawn")
    ps = [ctx.Process(target=_writer, args=(str(db), k, 60)) for k in range(3)]
    for p in ps:
        p.start()
    for p in ps:
        p.join(60)
        assert p.exitcode == 0
    s = Store(db)
    assert s.conn.execute("SELECT count(*) FROM audit_events").fetchone()[0] == 180
    assert s.verify_audit_chain()[0], s.verify_audit_chain()


def test_failed_write_rolls_back_system_and_event(tmp_path):
    from ai_governance.store import Store
    s = Store(tmp_path / "r.db")
    sys_ = s.new_system("u")
    before = s.conn.execute("SELECT count(*) FROM audit_events").fetchone()[0]
    with pytest.raises(TypeError):
        s.save(sys_, "u", "x", {"bad": object.__new__(type("X", (), {"__str__": None}))})
    assert s.conn.execute("SELECT count(*) FROM audit_events").fetchone()[0] == before
    assert s.get(sys_.id).version == 1 and s.verify_audit_chain()[0]


def test_concurrent_save_of_same_system_is_refused(tmp_path):
    from ai_governance.store import ConflictError, Store
    a, b = Store(tmp_path / "c.db"), Store(tmp_path / "c.db")
    s = a.new_system("u")
    x, y = a.get(s.id), b.get(s.id)
    a.save(x, "u", "system.updated", {"by": "A"})
    with pytest.raises(ConflictError, match="ændret af en anden"):
        b.save(y, "u", "system.updated", {"by": "B"})
    assert b.get(s.id).version == 2 and a.verify_audit_chain()[0]


# ---------------------------------------------------------------- R4-01 nye påkrævede spørgsmål
from ai_governance import lifecycle  # noqa: E402

DPO = {"dpo_advice": "Enig – ingen høj risiko ved aggregater", "dpo_name": "Dorte DPO"}


def _approve_dpia(svc, sid):
    svc.create_dpia(sid)
    d = svc.store.get(sid).dpia
    risks = [r.model_dump() | {"likelihood": 2, "severity": 2, "residual_likelihood": 1, "residual_severity": 1} for r in d.risks]
    svc.update_dpia(sid, {"sections": {k: "Tekst" for k in d.sections}, "risks": risks, "dpo_name": "Dorte DPO",
                          "dpo_advice": "OK", "residual_high_risk": False, "residual_rationale": "Lav"})
    svc.set_dpia_status(sid, "dpo_review")
    return svc.set_dpia_status(sid, "approved")


def _without(svc, sid, qid):
    """Simulér et system fra før spørgsmålet fandtes."""
    s = svc.store.get(sid)
    s.answers.pop(qid)
    return s


def test_new_question_keeps_approved_dpia_provisionally(svc, make_system, load_example):
    s = _approve_dpia(svc, make_system(load_example("tae-helbredsvurdering.yaml")).id)
    old = _without(svc, s.id, "minors_affected")
    lifecycle.recompute(old)
    assert old.dpia.needs_review is False
    assert any("gælder foreløbigt" in p and "minors_affected" in p for p in old.classification.open_points)
    assert old.classification.status == "pending_answers"
    # Svaret "nej" bekræfter godkendelsen; svaret "ja" ændrer grundlaget
    for value, stale in (("no", False), ("yes", True)):
        x = old.model_copy(deep=True)
        x.answers["minors_affected"] = type(x.answers["personal_data"])(value=value)
        lifecycle.recompute(x)
        assert x.dpia.needs_review is stale, value


def test_new_question_keeps_controller_decision_provisionally(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    s = svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", **DPO)
    old = _without(svc, s.id, "minors_affected")
    lifecycle.recompute(old)
    f = old.classification.facts
    assert f["gdpr.dpia_status"] == "decided_not_required"
    assert any(i.id == "dpia_screening_decision_provisional" for i in old.classification.issues)
    assert not any(i.id == "dpia_decision_stale" for i in old.classification.issues)


def test_changed_answer_still_lapses_decision(svc, make_system, load_example):
    """Foreløbig gyldighed gælder kun ubesvarede spørgsmål – et ændret svar ophæver stadig beslutningen."""
    s = make_system(load_example("levetidsmodel.yaml"))
    s = svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", **DPO)
    s, _ = svc.record_answers(s.id, {"data_combination": True}, source="user")
    assert any(i.id == "dpia_decision_stale" for i in s.classification.issues)


def test_fasttrack_gets_new_profile_answers(svc):
    from ai_governance.fasttrack import status
    prof = knowledge.fasttrack_profile("copilot_studio")
    basis = {"system_name": "Agent", "description": "Svarer på spørgsmål", "purpose": "Hurtige svar",
             "business_unit": "HR", "system_owner": "hr.chef", "lifecycle_stage": "pilot"}
    f = svc.start_fasttrack("copilot_studio", basis, {c["id"]: "no" for c in prof["checks"]})
    old = _without(svc, f.id, "minors_affected")
    svc.store.save(old, "migration-test", "test.simulate_pre_013")
    st = svc.reassess()
    assert [x["id"] for x in st] == [f.id]
    s = svc.store.get(f.id)
    assert status(s)["state"] == "active" and s.answers["minors_affected"].value == "no"
    assert s.answers["minors_affected"].source == "fasttrack"
    events = [r["action"] for r in svc.store.events(f.id)]
    assert "fasttrack.migrated" in events and s.classification.status == "complete"


# ---------------------------------------------------------------- R4-04 DPO som identitet
from ai_governance.service import GovernanceService  # noqa: E402


def test_configured_dpo_login_cannot_approve_dpia(svc, make_system, load_example):
    """Review-probe P1: aktøren 'dorte.dpo' godkendte en DPIA, hvor DPO'en hed 'Dorte DPO'."""
    s = make_system(load_example("tae-sagsbehandling.yaml"))
    dpo = GovernanceService(svc.store, actor="dorte.dpo")
    with pytest.raises(ValueError, match="godkender ikke"):
        _approve_dpia(dpo, s.id)
    d = svc.store.get(s.id).dpia
    assert (d.dpo_user, d.dpo_name) == ("dorte.dpo", "Dorte DPO")
    s = _approve_dpia(GovernanceService(svc.store, actor="controller.jens"), make_system(load_example("tae-sagsbehandling.yaml")).id)
    assert s.dpia.status == "approved"


def test_dpo_must_be_a_configured_dpo(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    with pytest.raises(ValueError, match="konfigurerede DPO"):
        svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", dpo_advice="Enig – ingen høj risiko ved aggregater", dpo_name="Ukendt Person")
    with pytest.raises(ValueError, match="træffer ikke beslutningen"):
        GovernanceService(svc.store, actor="DORTE.DPO").record_decision(
            s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", dpo_advice="Enig – ingen høj risiko ved aggregater", dpo_name="dorte.dpo")
    s = svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", dpo_advice="Enig – ingen høj risiko ved aggregater", dpo_name="dorte.dpo")
    dec = s.decisions["dpia_screening"]
    assert (dec.dpo_user, dec.dpo_name) == ("dorte.dpo", "Dorte DPO")


def test_without_roles_dpo_is_free_text(svc, make_system, load_example, tmp_path, monkeypatch):
    from ai_governance import config
    f = tmp_path / "s.yaml"
    f.write_text("app: {title: X}\n", encoding="utf-8")
    monkeypatch.setenv("AIGOV_SETTINGS", str(f))
    config.settings.cache_clear()
    try:
        s = make_system(load_example("levetidsmodel.yaml"))
        s = svc.record_decision(s.id, "dpia_screening", "no_high_risk", "Kun aggregerede tal – ingen enkeltpersoner", dpo_advice="Enig – ingen høj risiko ved aggregater", dpo_name="Hvem Som Helst")
        assert (s.decisions["dpia_screening"].dpo_user, s.decisions["dpia_screening"].dpo_name) == ("", "Hvem Som Helst")
    finally:
        monkeypatch.delenv("AIGOV_SETTINGS")
        config.settings.cache_clear()


def test_meta_lists_configured_dpos():
    from ai_governance import views
    assert {"user": "dorte.dpo", "name": "Dorte DPO"} in views.meta()["dpos"]


# ---------------------------------------------------------------- R4-05 fasttrack-dækning
def test_fasttrack_covers_platform_gdpr_requirements(svc):
    prof = knowledge.fasttrack_profile("copilot_studio")
    basis = {"system_name": "Agent", "description": "Svarer på spørgsmål", "purpose": "Hurtige svar",
             "business_unit": "HR", "system_owner": "hr.chef", "lifecycle_stage": "pilot"}
    f = svc.start_fasttrack("copilot_studio", basis, {c["id"]: "no" for c in prof["checks"]})
    st = {o.requirement_id: o.status for o in f.obligations}
    for rid in ("GDPR-ART13-14", "GDPR-ART25", "GDPR-ART32", "GDPR-ART33-34"):
        assert st[rid] == "implemented", rid
    assert set(f.fasttrack.covered) >= {"GDPR-ART13-14", "GDPR-ART25", "GDPR-ART32", "GDPR-ART33-34"}


# ---------------------------------------------------------------- R4-06 hændelsespligter synlige
def test_incident_duties_are_visible_in_state_api_and_dossier(svc, make_system, load_example):
    from ai_governance import report, views
    from ai_governance.web.api import GovernanceApi, dispatch
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    inc = views.state(svc.store, s)["incidents"]
    tracks = {t["id"]: t for t in inc["tracks"]}
    assert set(tracks) == {"ai_act", "dora", "gdpr"} and inc["rule"] == "provider_art73"
    g = {d["id"]: d for d in tracks["gdpr"]["duties"]}
    assert g["gdpr_notify_authority"]["deadline"] == "senest 72 timer"
    assert g["gdpr_notify_subjects"]["condition"].startswith("Ved sandsynligvis høj risiko")
    st, data = dispatch(GovernanceApi(svc.store), "GET", f"/api/systems/{s.id}/incident-duties")
    assert st == 200 and data == inc
    md = report.render(s)
    assert "## Ved en hændelse" in md and "senest 72 timer" in md and "Art. 73(2)" in md


def test_no_gdpr_track_shown_without_personal_data(svc, make_system):
    from ai_governance import incidents
    from ai_governance.classification import classify
    inc = incidents.overview(classify({"personal_data": False}))
    assert [t["id"] for t in inc["tracks"]] == ["dora"]


# ---------------------------------------------------------------- R4-07 normative tekster
@pytest.fixture
def kb(tmp_path):
    dst = tmp_path / "knowledge"
    shutil.copytree(knowledge.knowledge_dir(), dst)
    return dst


def _edit(path, old, new):
    t = path.read_text(encoding="utf-8")
    assert old in t
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


@pytest.mark.parametrize("file,old,new", [
    ("intake/questionnaire.yaml", "Bruger systemet følsomme oplysninger – fx om helbred – eller oplysninger om strafbare forhold?",
     "Behandles helbredsoplysninger?"),
    ("intake/fasttrack.yaml", "Bruges agenten af flere afdelinger eller hele virksomheden?", "Bruges agenten af hele virksomheden?"),
    ("gdpr/dpia_template.yaml", "prefill: [purpose, use_cases, ropa_reference]", "prefill: [purpose, use_cases]"),
])
def test_meaningful_text_changes_rule_version(kb, file, old, new):
    v0 = knowledge.rule_version_of(kb)
    _edit(kb / file, old, new)
    assert knowledge.rule_version_of(kb) != v0


def test_guidance_edit_in_template_keeps_rule_version(kb):
    v0 = knowledge.rule_version_of(kb)
    t = (kb / "gdpr" / "dpia_template.yaml").read_text(encoding="utf-8")
    import re
    m = re.search(r"guidance: (.+)", t)
    _edit(kb / "gdpr" / "dpia_template.yaml", m.group(0), m.group(0) + " Se også vejledningen.")
    assert knowledge.rule_version_of(kb) == v0


# ---------------------------------------------------------------- R4-08 kvalitet og størrelse af fritekst
@pytest.mark.parametrize("text", ["x", "TODO", "tbd – udfyldes", "OK", "Begrundet"])
def test_placeholder_rationale_is_refused(svc, make_system, load_example, text):
    s = make_system(load_example("levetidsmodel.yaml"))
    with pytest.raises(ValueError, match="mindst 20 tegn"):
        svc.record_decision(s.id, "dpia_screening", "dpia_required", text, **DPO)


def test_short_dpo_advice_and_criteria_rationale_are_refused(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    with pytest.raises(ValueError, match="DPO'ens rådgivning"):
        svc.record_decision(s.id, "dpia_screening", "dpia_required", "Forsigtighed – vi laver en fuld DPIA",
                            dpo_advice="Enig", dpo_name="Dorte DPO")


@pytest.mark.parametrize("ref", ["TODO", "afventer", "EU-DB", "x"])
def test_placeholder_reference_is_refused(ref):
    from ai_governance.service import reference_value
    with pytest.raises(ValueError, match="pladsholder"):
        reference_value(ref)
    assert reference_value("") == "" and reference_value(" EU-DB  2027-0042 ") == "EU-DB 2027-0042"


def test_oversized_fields_are_refused_by_api(svc, make_system, load_example):
    from ai_governance.web.api import GovernanceApi, dispatch
    s = make_system(load_example("pensionsraadgiver-chat.yaml"))
    api = GovernanceApi(svc.store)
    status, data = dispatch(api, "POST", f"/api/systems/{s.id}/decisions/art6_3",
                            {"outcome": "approved", "rationale": "x" * 10_001}, "u1")
    assert status == 413 and "for langt" in data["detail"]
    status, _ = dispatch(api, "PATCH", f"/api/systems/{s.id}/answers", {f"k{i}": 1 for i in range(501)}, "u1")
    assert status == 413


# ---------------------------------------------------------------- R4-09 konkrete årsager og art. 49-opfølgning
def test_passed_planned_date_gives_specific_stale_reason(svc, make_system, load_example):
    from ai_governance import lifecycle
    s = make_system(load_example("tae-helbredsvurdering.yaml") | {"lifecycle_stage": "production", "placed_on_market_date": "2027-11-30",
                          "significant_change_after_cutoff": "no"})
    a = lifecycle.assessment(s, "2027-12-01")
    assert not a["current"]
    assert any("2027-11-30" in r and "passeret" in r for r in a["reasons"])
    assert not any(r.startswith("Resultatet ændres") for r in a["reasons"])


# ---------------------------------------------------------------- specs/021 F7 risikokataloget i DPIA-grundlaget
from ai_governance import dpia as dpia_mod  # noqa: E402
def test_changed_catalogue_makes_approved_dpia_stale(svc, make_system, load_example):
    s = _approve_dpia(svc, make_system(load_example("tae-helbredsvurdering.yaml")).id)
    assert s.dpia.needs_review is False
    assert "catalogue" in s.dpia.approved_values
    before = set(s.dpia.approved_values["catalogue"])
    s, _ = svc.record_answers(s.id, {"techniques": ["machine_learning", "generative_llm"]}, source="user")
    assert "hallucination" in set(dpia_mod.catalogue_ids(s)) - before
    assert s.dpia.needs_review is True
    assert any(i.id == "approval_stale.dpia" and "foreslåede risici" in i.message for i in s.classification.issues)


def test_catalogue_change_alone_is_enough(svc, make_system, load_example):
    """Kun kataloget ændres: screeningen og skabelonens svar er de samme (review-probe F7)."""
    s = _approve_dpia(svc, make_system(load_example("tae-helbredsvurdering.yaml")).id)
    s = svc.store.get(s.id)
    old = dict(s.dpia.approved_values)
    s.dpia.approved_values = {**old, "catalogue": [c for c in old["catalogue"] if c != old["catalogue"][0]]}
    lifecycle.recompute(s)
    assert s.dpia.needs_review is True


def test_old_approval_adopts_catalogue_without_going_stale(svc, make_system, load_example):
    """En godkendelse fra før specs/021 har intet katalog – det aktuelle bliver udgangspunkt."""
    s = _approve_dpia(svc, make_system(load_example("tae-helbredsvurdering.yaml")).id)
    s = svc.store.get(s.id)
    s.dpia.approved_values = {k: v for k, v in s.dpia.approved_values.items() if k != "catalogue"}
    lifecycle.recompute(s)
    assert s.dpia.needs_review is False
    assert s.dpia.approved_values["catalogue"] == dpia_mod.catalogue_ids(s)


def test_existing_dpia_gets_missing_catalogue_risks(svc, make_system, load_example):
    from ai_governance.web.api import GovernanceApi, dispatch
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    svc.create_dpia(s.id)
    api = GovernanceApi(svc.store)
    st, data = dispatch(api, "GET", f"/api/systems/{s.id}/dpia", None, "u1")
    assert st == 200 and data["missing_risks"] == []
    svc.record_answers(s.id, {"techniques": ["machine_learning", "generative_llm"]}, source="user")
    st, data = dispatch(api, "GET", f"/api/systems/{s.id}/dpia", None, "u1")
    assert [r["id"] for r in data["missing_risks"]] == ["hallucination"]
    st, data = dispatch(api, "PATCH", f"/api/systems/{s.id}/dpia", {"risks": data["dpia"]["risks"] + data["missing_risks"]}, "u1")
    assert st == 200 and data["missing_risks"] == []
