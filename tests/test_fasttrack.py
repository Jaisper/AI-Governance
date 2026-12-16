"""Feature 010 – fasttrack for agenter bygget af medarbejdere (Copilot Studio)."""
import json
from datetime import date

import pytest

from ai_governance import knowledge
from ai_governance.classification import classify
from ai_governance.fasttrack import FastTrackError
from ai_governance.models import FastTrack
from ai_governance.service import GovernanceService
from ai_governance.store import Store
from ai_governance.web.api import GovernanceApi, dispatch

PROFILE = knowledge.fasttrack_profile("copilot_studio")
CHECK_IDS = [c["id"] for c in PROFILE["checks"]]
BASIS = {
    "system_name": "HR-politik-agent", "description": "Svarer på spørgsmål om personalehåndbogen",
    "purpose": "Hurtigere svar til medarbejdere", "business_unit": "HR", "system_owner": "hr.chef",
    "lifecycle_stage": "pilot",
}
ALL_NO = {c: "no" for c in CHECK_IDS}
def audit(store, sid):
    return [{"event": r["action"], "payload": json.loads(r["payload"])} for r in store.events(sid)]


SEVERITY = {"out_of_scope": 0, "minimal": 1, "limited": 2, "undetermined": 3, "high": 4, "prohibited": 5}


@pytest.fixture
def svc(tmp_path):
    return GovernanceService(Store(str(tmp_path / "t.db")), actor="tester")


def test_profile_answers_are_valid_questionnaire_answers():
    qmap = knowledge.questionnaire().by_id()
    for qid in [*PROFILE["ask"], *PROFILE["platform_answers"], *PROFILE["pass_answers"]]:
        assert qid in qmap, qid
    assert not set(PROFILE["platform_answers"]) & set(PROFILE["pass_answers"])
    for c in PROFILE["checks"]:
        assert c["reason"] and c["reference"], c["id"]


def test_all_no_gives_fasttrack_with_normal_classification(svc):
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    assert s.fasttrack.outcome == "passed" and s.fasttrack.reasons == []
    assert s.fasttrack.recheck_due > date.today().isoformat()
    # Samme klassifikation som det normale forløb med de samme svar (FR-3)
    expected = classify(s.answer_values())
    assert s.classification.facts == expected.facts
    assert s.classification.facts["ai_act.risk_class"] == "limited"   # chat → art. 50
    assert s.classification.facts["dora.third_party"] is True
    assert s.answers["use_cases"].source == "fasttrack" and s.answers["system_name"].source == "user"
    # Art. 50(1) er udbyderens pligt; idriftsætteren kontrollerer oplysningen (specs/011, R2-29)
    assert "AIA-ART50-VERIFY-D" in {o.requirement_id for o in s.obligations}
    # Komplet registrering: kan gå videre til vurdering og synkronisering
    from ai_governance.intake.engine import missing_required
    assert missing_required(s) == []


@pytest.mark.parametrize("check", CHECK_IDS)
@pytest.mark.parametrize("value", ["yes", "unknown"])
def test_any_yes_or_unknown_refers_to_normal_flow(svc, check, value):
    s = svc.start_fasttrack("copilot_studio", BASIS, {**ALL_NO, check: value})
    assert s.fasttrack.outcome == "referred"
    assert len(s.fasttrack.reasons) == 1 and s.fasttrack.recheck_due is None
    # Kun platformens svar er skrevet – resten skal besvares i det normale forløb
    for qid in PROFILE["pass_answers"]:
        assert qid not in s.answers, qid
    assert s.classification.facts["ai_act.risk_class"] == "undetermined"


def test_fasttrack_is_never_milder_than_normal_flow(svc):
    """Den strengeste klasse, en henvist agent kan ende med, er mindst lige så streng som fasttrackets."""
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    ft_class = s.classification.facts["ai_act.risk_class"]
    # Samme agent, men hvor brugeren i det normale forløb svarer, at den bruges i rekruttering
    values = {**s.answer_values(), "use_cases": ["internal_productivity", "recruitment_hr"],
              "annex_iii_derogation": ["none"]}
    assert SEVERITY[classify(values).facts["ai_act.risk_class"]] >= SEVERITY[ft_class]


def test_validation_happens_before_system_is_created(svc):
    with pytest.raises(FastTrackError, match="stopspørgsmål"):
        svc.start_fasttrack("copilot_studio", BASIS, {CHECK_IDS[0]: "no"})
    with pytest.raises(FastTrackError, match="mangler"):
        svc.start_fasttrack("copilot_studio", {"system_name": "X"}, ALL_NO)
    with pytest.raises(FastTrackError, match="uden for"):
        svc.start_fasttrack("copilot_studio", {**BASIS, "use_cases": ["marketing"]}, ALL_NO)
    with pytest.raises(FastTrackError, match="ja, nej"):
        svc.start_fasttrack("copilot_studio", BASIS, {**ALL_NO, CHECK_IDS[0]: "måske"})
    with pytest.raises(FastTrackError, match="Ukendt"):
        svc.start_fasttrack("findes_ikke", BASIS, ALL_NO)
    assert svc.store.list() == []


def test_changed_pass_answer_lapses_fasttrack(svc):
    from ai_governance.fasttrack import status
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    assert status(s)["state"] == "active"
    s, _ = svc.record_answers(s.id, {"use_cases": ["internal_productivity", "marketing"]})
    st = status(s)
    assert st["state"] == "lapsed" and st["broken"] == ["use_cases"]
    with pytest.raises(FastTrackError, match="gælder ikke"):
        svc.recheck_fasttrack(s.id, ALL_NO)


def test_recheck_renews_or_sends_answers_back_for_review(svc):
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    s.fasttrack.recheck_due = "2000-01-01"
    svc.store.save(s, "tester", "test.backdate", {})
    from ai_governance.fasttrack import status
    assert status(svc.store.get(s.id))["recheck_overdue"] is True
    s = svc.recheck_fasttrack(s.id, ALL_NO)
    assert s.fasttrack.recheck_due > date.today().isoformat()
    s = svc.recheck_fasttrack(s.id, {**ALL_NO, "takes_actions": "yes"})
    assert s.fasttrack.outcome == "referred"
    assert all(not s.answers[q].confirmed for q in PROFILE["pass_answers"])  # skal gennemgås igen


def test_audit_trail_records_checks(svc):
    s = svc.start_fasttrack("copilot_studio", BASIS, {**ALL_NO, "customer_data": "unknown"})
    events = [e for e in audit(svc.store, s.id) if e["event"].startswith("fasttrack.")]
    assert events[-1]["event"] == "fasttrack.referred"
    assert events[-1]["payload"]["checks"]["customer_data"] == "unknown"
    assert svc.store.verify_audit_chain()[0]


REFS = {"dpia": "DPIA-2026-014", "ropa": "BA-112", "dora_roi": "C-0042", "dora_contract": "C-0042-DORA",
        "ai_notice": "Skabelon v1",
        "privacy_notice": "PN-3", "privacy_by_design": "IT-SEC-112", "security": "M365-BL", "incident_process": "DPO-07",
        "tia": "TIA-3", "transfer_basis": "MS-DPA", "tpa": "TPA-11", "legal_basis": "DPO-12",
        # specs/027
        "dpa": "MS-PSDPA", "ict_framework": "IKT-RAMME", "ict_protection": "IT-SEC-115", "ict_detection": "IT-SEC-120",
        "backup": "BACKUP-PP", "ict_incidents": "IT-OPS-03", "resilience_testing": "TEST-2026", "ai_governance": "AI-POL-2",
        "ai_literacy": "COPILOT-KURSUS", "gpai": "MS-MODELDOK"}


@pytest.fixture
def refs(monkeypatch):
    """Platformens referencer (config/settings.yaml → fasttrack.copilot_studio)."""
    from ai_governance import fasttrack as ft
    holder = dict(REFS)
    monkeypatch.setattr(ft, "coverage_refs", lambda pid: holder)
    return holder


def _ob(s, rid):
    return next(o for o in s.obligations if o.requirement_id == rid)


def test_typical_agent_dpia_and_art30_are_covered_by_platform(svc, refs):
    """specs/011 (R2-06): medarbejdere er sårbare registrerede efter EDPB WP248 (ulige magtforhold), uden
    indsnævring. Ny teknologi + sårbare registrerede = Datatilsynets liste pkt. 4 → DPIA påkrævet.
    Kravet dækkes af platformens fælles DPIA (art. 35(1), 2. pkt.); art. 30 af platformens behandlingsaktivitet."""
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    f = s.classification.facts
    assert f["gdpr.dpia_required"] is True and f["gdpr.dpia_status"] == "required"
    assert sorted(f["gdpr.dpia_criteria"]) == ["innovative_technology", "vulnerable_subjects"]
    assert _ob(s, "GDPR-ART35").status == "implemented"
    assert _ob(s, "GDPR-ART30").status == "implemented"
    assert s.fasttrack.covered == ["AIA-ART4", "AIA-ART50-VERIFY-D", "AIA-GPAI-DEPLOY", "DORA-ART10", "DORA-ART12",
                                   "DORA-ART17-19", "DORA-ART24", "DORA-ART28", "DORA-ART28-4", "DORA-ART30-2",
                                   "DORA-ART5-6", "DORA-ART9", "GDPR-ART13-14", "GDPR-ART25", "GDPR-ART28", "GDPR-ART30",
                                   "GDPR-ART32", "GDPR-ART33-34", "GDPR-ART35", "GDPR-ART44-46", "GDPR-ART5-6", "GDPR-TIA",
                                   "PEN-SII-GOV"]
    assert s.answers["ropa_reference"].value == "BA-112" and s.answers["ropa_reference"].source == "fasttrack"
    payload = audit(svc.store, s.id)[-1]["payload"]
    assert payload["platform_coverage"] == {"GDPR-ART35": "DPIA-2026-014", "GDPR-ART30": "BA-112",
                                            "DORA-ART28": "C-0042", "DORA-ART30-2": "C-0042-DORA",
                                            "AIA-ART50-VERIFY-D": "Skabelon v1", "GDPR-ART13-14": "PN-3",
                                            "GDPR-ART25": "IT-SEC-112", "GDPR-ART32": "M365-BL", "GDPR-ART33-34": "DPO-07",
                                            "GDPR-TIA": "TIA-3", "GDPR-ART44-46": "MS-DPA", "DORA-ART28-4": "TPA-11",
                                            "GDPR-ART5-6": "DPO-12", "GDPR-ART28": "MS-PSDPA",
                                            "DORA-ART5-6": "IKT-RAMME", "DORA-ART9": "IT-SEC-115",
                                            "DORA-ART10": "IT-SEC-120", "DORA-ART12": "BACKUP-PP",
                                            "DORA-ART17-19": "IT-OPS-03", "DORA-ART24": "TEST-2026",
                                            "PEN-SII-GOV": "AI-POL-2", "AIA-ART4": "COPILOT-KURSUS",
                                            "AIA-GPAI-DEPLOY": "MS-MODELDOK"}


def test_only_cmdb_registration_is_left_for_the_agent(svc, refs):
    """specs/027: med »nej« til alle stopspørgsmål er alle krav platformens eller virksomhedens – undtagen
    registreringen som IKT-aktiv (DORA art. 8), som er agentens egen."""
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    assert [o.requirement_id for o in s.obligations if o.status == "open"] == ["DORA-ART8"]


def test_platform_coverage_settings_example_is_complete():
    """Eksempelkonfigurationen har en reference for hver platformsdækning, så nye nøgler ikke glemmes."""
    import yaml
    from pathlib import Path
    cfg = yaml.safe_load((Path(__file__).resolve().parents[1] / "config" / "settings.example.yaml").read_text("utf-8"))
    keys = {c["key"] for c in PROFILE["platform_coverage"]}
    assert keys == set(cfg["fasttrack"]["copilot_studio"]), keys ^ set(cfg["fasttrack"]["copilot_studio"])


def test_documents_are_marked_covered_not_to_be_created(svc, refs):
    from ai_governance import views
    st = views.state(svc.store, svc.start_fasttrack("copilot_studio", BASIS, ALL_NO))
    docs = {d["type"]: d for d in st["documents"]}
    assert docs["ropa"]["covered"]["reference"] == "BA-112"
    # Ingen dokumenter skal oprettes for en agent med "nej" til alle stopspørgsmål
    assert all(d.get("covered") for d in st["documents"] if d["triggered"]), [d["type"] for d in st["documents"]]


def test_without_references_requirements_await_the_platform(svc, refs):
    refs.clear()
    from ai_governance import views
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    assert _ob(s, "GDPR-ART30").status == "open"
    assert "ropa_reference" not in s.answers
    docs = {d["type"]: d for d in views.state(svc.store, s)["documents"]}
    assert docs["ropa"]["covered"]["reference"] is None  # "afventer platformen" – ikke "opret selv"


def test_coverage_is_withdrawn_when_fasttrack_lapses(svc, refs):
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    s, _ = svc.record_answers(s.id, {"special_categories": True})   # nu følsomme oplysninger
    assert _ob(s, "GDPR-ART35").status == "open" and _ob(s, "GDPR-ART30").status == "open"
    assert s.fasttrack.covered == []
    from ai_governance import views
    assert all("covered" not in d for d in views.state(svc.store, s)["documents"])


def test_referred_agent_gets_no_coverage(svc, refs):
    s = svc.start_fasttrack("copilot_studio", BASIS, {**ALL_NO, "customer_data": "yes"})
    assert s.fasttrack.covered == [] and "ropa_reference" not in s.answers


def test_manual_status_is_not_reverted_by_coverage(svc, refs):
    refs.clear()
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    s = svc.set_obligation_status(s.id, "GDPR-ART30", "implemented", evidence_ref="ROPA-17")   # sat af en person
    s, _ = svc.record_answers(s.id, {"special_categories": True})
    assert _ob(s, "GDPR-ART30").status == "implemented"


def test_api_routes(tmp_path):
    api = GovernanceApi(Store(str(tmp_path / "t.db")))
    st, data = dispatch(api, "GET", "/api/fasttrack")
    assert st == 200 and data["profiles"][0]["id"] == "copilot_studio"
    st, s = dispatch(api, "POST", "/api/fasttrack/copilot_studio", {"answers": BASIS, "checks": ALL_NO})
    assert st == 200 and s["system"]["fasttrack"]["state"] == "active" and s["next_step"] == "vurdering"
    st, err = dispatch(api, "POST", "/api/fasttrack/copilot_studio", {"answers": BASIS, "checks": {}})
    assert st == 400 and "stopspørgsmål" in err["detail"]
    st, s2 = dispatch(api, "POST", f"/api/systems/{s['system']['id']}/fasttrack/recheck", {"checks": ALL_NO})
    assert st == 200
    st, lst = dispatch(api, "GET", "/api/systems")
    assert lst["items"][0]["fasttrack"] == "active"


def test_fasttrack_model_roundtrip():
    ft = FastTrack(profile="copilot_studio", outcome="passed", checks=ALL_NO)
    assert FastTrack.model_validate(ft.model_dump()) == ft


def test_fasttrack_answers_carry_their_reason(svc):
    """Svar, som fasttracket udfylder, viser hvorfor – fx personoplysninger trods nej til kundedata."""
    s = svc.start_fasttrack("copilot_studio", BASIS, ALL_NO)
    assert s.answers["personal_data"].value is True
    assert "medarbejdernes" in s.answers["personal_data"].note
    for qid in PROFILE["pass_answers"]:
        assert s.answers[qid].note, qid
    for qid in PROFILE["answer_notes"]:
        assert qid in PROFILE["pass_answers"] or qid in PROFILE["platform_answers"], qid
