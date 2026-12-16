"""Feature 025 – dokumentskabeloner for krav, der opfyldes her i løsningen (AI Governance)."""
from test_artefacts import approve, obligation, types_for

from ai_governance import artefacts as A
from ai_governance import implementation as impl
from ai_governance import knowledge

NEW_TYPES = ("scope", "legal_basis", "deployer_input", "employee_info", "annex_iv", "conformity", "gpai", "misuse_safeguards")


def test_every_governance_requirement_has_a_template():
    """Krav, der ejes af AI Governance, skal kunne opfyldes her: ved et dokument eller DPIA'en (FR-3)."""
    own = {r.id for r in knowledge.requirements() if r.system_of_record == "governance_store"}
    covered = {r for t in A.types().values() for r in t.get("satisfies") or []} | set(impl._BUILT_IN)
    assert own <= covered, own - covered


def test_new_types_only_satisfy_governance_requirements():
    reqs = {r.id: r for r in knowledge.requirements()}
    for tid in NEW_TYPES:
        t = A.get_type(tid)
        assert t["satisfies"] and all(reqs[r].system_of_record == "governance_store" for r in t["satisfies"]), tid


def test_legal_basis_shows_only_relevant_sections(make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    assert "legal_basis" in types_for(s)
    ids = [x["id"] for x in A.visible_sections(A.get_type("legal_basis"), s)]
    assert ids == ["purpose", "basis_operation", "basis_training", "conclusion"]
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    assert "art9" in [x["id"] for x in A.visible_sections(A.get_type("legal_basis"), s)]


def test_legal_basis_approval_implements_all_its_requirements(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    s = svc.create_artefact(s.id, "legal_basis")
    assert A.has_todo(s.artefacts["legal_basis"].sections["basis_operation"])   # [angiv litra] skal udfyldes
    s = approve(svc, s, "legal_basis")
    doc = s.artefacts["legal_basis"].id
    for rid in ("GDPR-ART5-6", "PEN-HEALTH-DATA"):
        o = obligation(s, rid)
        assert o.status == "implemented" and o.evidence_ref == doc, rid


def test_scope_review_document(svc, make_system, load_example):
    a = load_example("levetidsmodel.yaml") | {"techniques": ["statistical"]}
    s = make_system(a)
    assert s.classification.facts["ai_act.scope_review_needed"] is True
    assert "scope" in types_for(s)
    s = svc.create_artefact(s.id, "scope")
    s = approve(svc, s, "scope", outcome="not_ai_system")
    assert obligation(s, "AIA-SCOPE-REVIEW").status == "implemented"


def test_deployer_input_for_high_risk_deployer(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    assert "deployer_input" in types_for(s)
    assert "dpia_use" in [x["id"] for x in A.visible_sections(A.get_type("deployer_input"), s)]
    s = svc.create_artefact(s.id, "deployer_input")
    s = approve(svc, s, "deployer_input")
    assert {obligation(s, r).status for r in ("AIA-ART26-4-D", "AIA-ART26-9-D")} == {"implemented"}


def test_employee_info_for_hr(svc, make_system, load_example):
    a = load_example("levetidsmodel.yaml") | {"use_cases": ["recruitment_hr"], "affects_natural_persons": True}
    s = make_system(a)
    assert "employee_info" in types_for(s)
    assert "proportionality" in [x["id"] for x in A.visible_sections(A.get_type("employee_info"), s)]
    s = svc.create_artefact(s.id, "employee_info")
    s = approve(svc, s, "employee_info")
    assert obligation(s, "PEN-HR").status == "implemented"


# ---------------------------------------------------------------- fase 2: udbyderens dokumentation
def test_provider_documents_for_own_high_risk_system(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))      # udviklet internt → udbyder
    assert {"annex_iv", "conformity"} <= types_for(s)
    s = svc.create_artefact(s.id, "annex_iv")
    s = svc.create_artefact(s.id, "conformity")
    c = s.artefacts["conformity"].sections
    assert c["procedure"].startswith("Bilag III pkt. 5c: intern kontrol efter bilag VI")
    assert c["technical_doc"].startswith(s.artefacts["annex_iv"].id)
    s = approve(svc, s, "annex_iv")
    assert {obligation(s, r).status for r in ("AIA-ART10", "AIA-ART11", "AIA-ART13", "AIA-ART14-P")} == {"implemented"}
    s = approve(svc, s, "conformity")
    assert obligation(s, "AIA-ART43-49").evidence_ref == s.artefacts["conformity"].id


def test_deployer_only_gets_no_provider_documents(make_system, load_example):
    s = make_system(load_example("pensionsraadgiver-chat.yaml"))
    assert not {"annex_iv", "conformity", "gpai"} & types_for(s)


def test_gpai_provider_document(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml") | {"uses_gpai": True, "develops_gpai": True})
    assert "gpai" in types_for(s)
    s = svc.create_artefact(s.id, "gpai")
    s = approve(svc, s, "gpai")
    assert obligation(s, "AIA-GPAI-PROVIDER").status == "implemented"


def test_misuse_safeguards_insufficient_does_not_satisfy(svc, make_system, load_example):
    a = load_example("levetidsmodel.yaml") | {"sourcing": "in_house", "generates_content": True, "synthetic_media": ["images"],
                                              "synthetic_media_intimate_purpose": "no", "synthetic_media_aup": True,
                                              "synthetic_media_safeguards": ["data_filtering", "refusal_training", "output_filters",
                                                                             "usage_restrictions", "abuse_detection", "notice_and_action"]}
    s = make_system(a)
    assert "misuse_safeguards" in types_for(s)
    s = svc.create_artefact(s.id, "misuse_safeguards")
    s = approve(svc, s, "misuse_safeguards", outcome="insufficient")
    assert obligation(s, "AIA-ART5-SYNTH-P").status != "implemented"
