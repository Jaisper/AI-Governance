"""specs/016: afhjælpning af review-fund R5-01 – R5-06 efter TIA og TPA."""
import json
from datetime import date

import pytest

from ai_governance import artefacts as A
from ai_governance import lifecycle
from ai_governance.classification import classify
from ai_governance.intake.engine import applicable_questions

from test_artefacts import approve

LONG = "Overførslen er lejlighedsvis og nødvendig for aftalens opfyldelse"


@pytest.fixture
def chat(load_example):
    return load_example("pensionsraadgiver-chat.yaml")


@pytest.fixture
def internal(load_example):
    return load_example("levetidsmodel.yaml")


def _events(svc, sid):
    return [{**e, "payload": json.loads(e["payload"])} for e in svc.store.events(sid)]


# ---------------------------------------------------------------- R5-02 manglende svar er konservativt
def test_missing_third_country_answer_assumes_transfer(svc, make_system, chat):
    a = dict(chat)
    a.pop("third_country_access")
    s = make_system(a)
    c = s.classification
    assert c.facts["gdpr.third_country_transfer"] is True and c.facts["gdpr.tia_required"] is True
    assert c.facts["gdpr.transfer_unclear"] is True
    assert any(i.id == "third_country_access_unclear" and i.kind == "missing_answer" for i in c.issues)
    assert c.status == "pending_answers"
    s = svc.create_artefact(s.id, "ropa")
    assert "| Overførsel til tredjelande | Uafklaret" in A.render(s, "ropa")


def test_missing_hosting_assumes_transfer(chat):
    a = dict(chat)
    a.pop("hosting")
    c = classify(a)
    assert c.facts["gdpr.third_country_transfer"] is True
    assert any(i.id == "hosting_unclear" for i in c.issues)


def test_internal_system_is_not_flagged(make_system, internal):
    c = make_system(internal).classification
    assert c.facts["gdpr.third_country_transfer"] is False
    assert not any(i.id in ("third_country_access_unclear", "hosting_unclear") for i in c.issues)


def test_answered_no_gives_no_transfer(make_system, chat):
    c = make_system(chat).classification
    assert c.facts["gdpr.third_country_transfer"] is False and not c.facts["gdpr.transfer_unclear"]


# ---------------------------------------------------------------- R5-05 samme leverandørbegreb som DORA
def test_saas_without_vendor_name_is_asked(make_system, chat):
    a = dict(chat) | {"sourcing": "saas", "external_services": False}
    a.pop("vendor")
    a.pop("third_country_access")
    s = make_system(a)
    assert s.classification.facts["dora.third_party"] is True
    assert "third_country_access" in {q.id for q in applicable_questions(s)}
    assert s.classification.facts["gdpr.third_country_transfer"] is True   # ubesvaret ⇒ antaget


# ---------------------------------------------------------------- R5-01 godkendelser bindes til værdier
def _approved_ropa(svc, make_system, answers):
    s = make_system(answers)
    s = svc.create_artefact(s.id, "ropa")
    return approve(svc, s, "ropa")


def test_approval_stores_values(svc, make_system, internal):
    s = _approved_ropa(svc, make_system, internal)
    a = s.artefacts["ropa"]
    assert a.approved_values and a.approved_values["triggered"] is True
    assert a.approved_basis == lifecycle.digest(a.approved_values)


def test_new_template_reference_with_same_content_keeps_approval(svc, make_system, internal):
    """En ny reference i skabelonen (her simuleret ved at fjerne den fra den gemte godkendelse) gør kun
    godkendelsen forældet, hvis den ændrer det forudfyldte indhold."""
    s = _approved_ropa(svc, make_system, internal)
    a = s.artefacts["ropa"]
    a.approved_values["facts"].pop("gdpr.third_country_transfer")
    a.approved_values["facts"].pop("gdpr.transfer_unclear")
    a.approved_values["answers"].pop("transfer_mechanism")
    stale, keep = lifecycle.check_approval(s, "ropa", a.approved_basis, a.approved_values)
    assert not stale and "gdpr.third_country_transfer" in keep["facts"]


def test_new_template_reference_that_changes_content_makes_stale(svc, make_system, chat):
    s = _approved_ropa(svc, make_system, chat)
    a = s.artefacts["ropa"]
    old = json.loads(json.dumps(a.approved_values))
    for k in ("gdpr.third_country_transfer", "gdpr.transfer_unclear"):
        old["facts"].pop(k)
    old["answers"].pop("third_country_access", None)
    s, _ = svc.record_answers(s.id, {"third_country_access": "yes", "transfer_mechanism": "scc"})
    stale, _ = lifecycle.check_approval(s, "ropa", None, old)
    assert stale


def test_legacy_hash_only_approval_survives_if_content_unchanged(svc, make_system, internal):
    s = _approved_ropa(svc, make_system, internal)
    a = s.artefacts["ropa"]
    a.approved_values, a.approved_basis = None, "0" * 64        # godkendt med en ældre skabelon
    stale, keep = lifecycle.check_approval(s, "ropa", a.approved_basis, a.approved_values)
    assert not stale and keep is not None


def test_legacy_hash_only_approval_is_stale_if_content_changed(svc, make_system, internal):
    s = _approved_ropa(svc, make_system, internal)
    s, _ = svc.record_answers(s.id, {"purpose": "Et helt andet formål med behandlingen af kundedata"})
    a = s.artefacts["ropa"]
    stale, _ = lifecycle.check_approval(s, "ropa", "0" * 64, None)
    assert stale


def test_changed_answer_still_makes_approval_stale(svc, make_system, internal):
    s = _approved_ropa(svc, make_system, internal)
    s, _ = svc.record_answers(s.id, {"purpose": "Et helt andet formål med behandlingen af kundedata"})
    assert s.artefacts["ropa"].needs_review


# ---------------------------------------------------------------- R5-03 struktureret konklusion
@pytest.fixture
def tia_system(svc, make_system, chat):
    s = make_system(chat | {"third_country_access": "yes", "transfer_mechanism": "scc"})
    return svc.create_artefact(s.id, "tia")


def test_outcome_is_required_before_approval(svc, tia_system):
    from test_artefacts import fill_required
    s = fill_required(svc, tia_system, "tia")
    s = svc.set_artefact_status(s.id, "tia", "review")
    with pytest.raises(ValueError, match="Vælg 'Konklusion'"):
        svc.set_artefact_status(s.id, "tia", "approved")
    with pytest.raises(ValueError, match="Ukendt konklusion"):
        svc.update_artefact(s.id, "tia", {"outcome": "maybe"})


def test_negative_tia_does_not_satisfy_requirement(svc, tia_system):
    s = approve(svc, tia_system, "tia", outcome="not_permitted")
    ob = {o.requirement_id: o.status for o in s.obligations}
    assert ob["GDPR-TIA"] != "implemented"
    c = s.classification
    assert any(i.id == "outcome.tia" and i.kind == "legal_review" for i in c.issues)
    assert c.status != "complete"
    assert "**Konklusion:** Overførslen må ikke ske" in A.render(s, "tia")
    ev = [e for e in _events(svc, s.id) if e["action"] == "artefact.status"][-1]
    assert ev["payload"]["outcome"] == "not_permitted"


def test_positive_tia_satisfies_requirement(svc, tia_system):
    s = approve(svc, tia_system, "tia", outcome="permitted_with_measures")
    assert {o.requirement_id: o.status for o in s.obligations}["GDPR-TIA"] == "implemented"
    assert not any(i.id == "outcome.tia" for i in s.classification.issues)


def test_rejected_supplier(svc, make_system, chat):
    s = svc.create_artefact(make_system(chat).id, "tpa")
    s = approve(svc, s, "tpa", outcome="rejected")
    assert {o.requirement_id: o.status for o in s.obligations}["DORA-ART28-4"] != "implemented"
    assert any(i.id == "outcome.tpa" for i in s.classification.issues)


# ---------------------------------------------------------------- R5-04 art. 49-beslutning
@pytest.fixture
def derog(make_system, chat):
    return make_system(chat | {"third_country_access": "yes", "transfer_mechanism": "derogation"})


def test_art49_derogation_can_be_decided_by_legal(svc, derog):
    c = derog.classification
    assert c.facts["gdpr.art49_status"] == "claimed" and c.status == "pending_legal_review"
    s = svc.record_decision(derog.id, "gdpr_art49", "approved", LONG)
    assert s.classification.facts["gdpr.art49_status"] == "approved"
    assert not any(i.id.startswith(("art49_gdpr", "gdpr_art49")) for i in s.classification.issues)


def test_art49_rejection_keeps_legal_issue(svc, derog):
    s = svc.record_decision(derog.id, "gdpr_art49", "rejected", LONG)
    assert s.classification.facts["gdpr.art49_status"] == "rejected"
    assert any(i.id == "art49_gdpr_rejected" for i in s.classification.issues)


def test_art49_decision_lapses_when_basis_changes(svc, derog):
    s = svc.record_decision(derog.id, "gdpr_art49", "approved", LONG)
    s, _ = svc.record_answers(s.id, {"purpose": "Et helt andet formål med behandlingen af kundedata"})
    assert s.classification.facts["gdpr.art49_status"] == "claimed"
    assert any(i.id == "gdpr_art49_decision_stale" for i in s.classification.issues)


def test_art49_decision_refused_without_derogation(svc, make_system, chat):
    s = make_system(chat)
    with pytest.raises(ValueError, match="art. 49"):
        svc.record_decision(s.id, "gdpr_art49", "approved", LONG)


# ---------------------------------------------------------------- R5-06 genvurdering og eksisterende aftaler
def test_tia_is_reviewed_at_least_yearly(svc, tia_system):
    s = approve(svc, tia_system, "tia")
    due = date.fromisoformat(s.artefacts["tia"].review_due)
    assert (due - date.today()).days <= 366


def test_tpa_asks_whether_contract_exists(svc, make_system, chat):
    s = svc.create_artefact(make_system(chat).id, "tpa")
    assert "Indgået:" in s.artefacts["tpa"].sections["contract_status"]
