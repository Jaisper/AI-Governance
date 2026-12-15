"""Feature 007 – dokumentmotor (udløste compliance-dokumenter)."""
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from ai_governance import artefacts as A
from ai_governance import knowledge
from ai_governance.mapping import build_payload
from ai_governance.web.app import create_app

EXAMPLES = sorted((Path(__file__).resolve().parents[1] / "examples").glob("*.yaml"))


def types_for(s):
    return {t["id"] for t in A.triggered_types(s)}


def obligation(s, rid):
    return next(o for o in s.obligations if o.requirement_id == rid)


def fill_required(svc, s, type_id, level=("review", True, "approve")):
    t = A.get_type(type_id)
    a = s.artefacts[type_id]
    patch = {sec["id"]: "Udfyldt" for sec in A.visible_sections(t, s)
             if (sec.get("required") in level and not a.sections.get(sec["id"], "").strip())
             or A.has_todo(a.sections.get(sec["id"]))}
    return svc.update_artefact(s.id, type_id, {"sections": patch}) if patch else s


def approve(svc, s, type_id, outcome=None):
    s = fill_required(svc, s, type_id)
    t = A.get_type(type_id)
    if t.get("outcome"):  # specs/016: struktureret konklusion – første udfald, der opfylder kravet
        outcome = outcome or next(k for k, o in t["outcome"]["options"].items() if o.get("satisfies"))
        s = svc.update_artefact(s.id, type_id, {"outcome": outcome})
    if "review" in A.transitions(A.get_type(type_id))[s.artefacts[type_id].status]:
        s = svc.set_artefact_status(s.id, type_id, "review")
    return svc.set_artefact_status(s.id, type_id, "approved")


# ---------------------------------------------------------------- vidensbase
def test_types_are_well_formed():
    qids = set(knowledge.questionnaire().by_id())
    reqs = {r.id for r in knowledge.requirements()}
    tps = A.types()
    assert {"fria", "ropa", "dora_roi", "dora_exit", "customer_texts", "sii_outsourcing", "art6_4"} <= set(tps)
    for t in tps.values():
        assert t["reference"] and t["trigger_text"] and t["id_prefix"]
        assert set(t.get("satisfies") or []) <= reqs, t["id"]
        assert t.get("format", "document") in ("document", "register")
        ids = [s["id"] for s in t["sections"]]
        assert len(ids) == len(set(ids)), t["id"]
        for s in t["sections"]:
            assert s.get("reference"), (t["id"], s["id"])
            assert s.get("kind", "text") in ("text", "line")
            assert s.get("required", False) in (False, True, "review", "approve")
            assert set(s.get("prefill") or []) <= qids, (t["id"], s["id"])


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_all_templates_render_on_examples(path, make_system, svc):
    s = make_system(yaml.safe_load(path.read_text(encoding="utf-8"))["answers"])
    s = svc.create_dpia(s.id) if s.classification.facts["gdpr.dpia_required"] else s
    for t in A.triggered_types(s):
        s = svc.create_artefact(s.id, t["id"])
        md = A.render(s, t["id"])
        assert "{" not in md.replace("{{", ""), (t["id"], md)   # ingen uløste pladsholdere
        assert "[[" not in md


# ---------------------------------------------------------------- udløsning
def test_triggers_follow_classification(make_system, load_example):
    high = make_system(load_example("tae-helbredsvurdering.yaml"))
    assert {"fria", "ropa", "customer_texts"} <= types_for(high)
    assert "art6_4" not in types_for(high)
    claims = make_system(load_example("tae-sagsbehandling.yaml"))
    assert {"dora_roi", "dora_exit"} <= types_for(claims)
    # specs/011 (R2-17): en IKT-tjeneste (DORA) er ikke i sig selv outsourcing efter Solvens II art. 13(28)
    assert "sii_outsourcing" not in types_for(claims)
    outsourced = make_system(load_example("tae-sagsbehandling.yaml") | {"sii_outsourcing": "yes", "sii_critical_function": "yes"})
    assert "sii_outsourcing" in types_for(outsourced)
    assert "fria" not in types_for(claims)
    chat = make_system(load_example("pensionsraadgiver-chat.yaml"))
    sections = [s["id"] for s in A.visible_sections(A.get_type("customer_texts"), chat)]
    assert "ai_disclosure" in sections and "art22_letter" not in sections
    longevity = make_system(load_example("levetidsmodel.yaml"))
    assert "dora_roi" not in types_for(longevity) and "customer_texts" not in types_for(longevity)


def test_derogation_triggers_art6_4(make_system, load_example):
    # Bilag III-anvendelse uden indbygget profilering (5c kan ikke undtages, specs/009)
    # specs/011 (R2-02): undtagelsen kræver et fuldstændigt grundlag og er kun "gjort gældende", indtil
    # Legal/Compliance har godkendt den – systemet behandles imens som højrisiko
    s = make_system(load_example("tae-helbredsvurdering.yaml") | {
        "use_cases": ["emotion_recognition"], "annex_iii_derogation": ["preparatory"], "profiling": False,
        "art6_3_material_influence": "no", "art6_3_no_significant_risk": "Output er kun et forberedende udtræk."})
    assert s.classification.facts["ai_act.art6_3_status"] == "claimed"
    assert s.classification.facts["ai_act.risk_class"] == "high"
    assert "art6_4" in types_for(s) and "fria" not in types_for(s)
    a = A.create(s, "art6_4")
    assert a.sections["annex"] == "Bilag III pkt. 1c"
    assert a.sections["profiling"].startswith("Bekræftet")


def test_create_refuses_untriggered_and_duplicates(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    with pytest.raises(ValueError, match="udløses ikke"):
        svc.create_artefact(s.id, "fria")
    svc.create_artefact(s.id, "ropa")
    with pytest.raises(ValueError, match="allerede"):
        svc.create_artefact(s.id, "ropa")
    with pytest.raises(KeyError):
        svc.create_artefact(s.id, "nope")


# ---------------------------------------------------------------- forudfyldning
def test_ropa_row_prefill(svc, make_system, load_example):
    s = make_system(load_example("tae-sagsbehandling.yaml"))
    s = svc.create_artefact(s.id, "ropa")
    sec = s.artefacts["ropa"].sections
    assert sec["system_id"] == s.id
    assert sec["controller"] == "Eksempel Pension"
    assert "følsomme" in sec["data"]
    assert sec["recipients"].startswith("Databehandler:")
    assert sec["transfers"].startswith("Nej")
    assert sec["dpia"] == "Påkrævet – ikke udarbejdet"
    assert sec["retention"].startswith("Input (") and "[angiv" in sec["retention"]   # skabelon (specs/023)
    header, values = A.row(s, "ropa")
    assert header[0] == "Behandlingsaktivitet" and len(header) == len(values)


def test_optional_segment_dropped_when_empty(make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    assert A.render_template("A[[ – {a:vendor}]]B", s) == "AB"
    assert A.render_template("[[{sys:id}]]", s) == s.id
    with pytest.raises(ValueError):
        A.render_template("{xyz:1}", s)


def test_fria_reuses_dpia(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    s = svc.create_dpia(s.id)
    s = svc.update_dpia(s.id, {"sections": {"measures": "Lægefaglig kontrol af alle afslag."}})
    s = svc.create_artefact(s.id, "fria")
    sec = s.artefacts["fria"].sections
    assert sec["process"] == s.dpia.sections["description"].strip()
    assert s.dpia.risks[0].title in sec["risks"]
    assert sec["measures"] == "Lægefaglig kontrol af alle afslag."
    assert sec["dpia_link"].startswith(f"Supplerer {s.dpia.id}")
    assert sec["notification"] == ""


def test_suggestion_follows_later_changes(svc, make_system, load_example):
    s = make_system(load_example("tae-sagsbehandling.yaml"))
    s = svc.create_artefact(s.id, "dora_roi")
    assert s.artefacts["dora_roi"].sections["exit_plan"] == "Nej"
    s = svc.create_artefact(s.id, "dora_exit")
    sec = next(x for x in A.get_type("dora_roi")["sections"] if x["id"] == "exit_plan")
    assert A.suggest(sec, s).startswith("Under udarbejdelse")


# ---------------------------------------------------------------- forløb
def test_fria_workflow_and_requirement(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    s = svc.create_artefact(s.id, "fria")
    with pytest.raises(ValueError, match="Kan ikke gå"):
        svc.set_artefact_status(s.id, "fria", "approved")
    s = fill_required(svc, s, "fria", level=("review", True))
    s = svc.set_artefact_status(s.id, "fria", "review")
    with pytest.raises(ValueError, match="Underretning"):
        svc.set_artefact_status(s.id, "fria", "approved")     # anmeldelse kræves først ved godkendelse
    s = svc.update_artefact(s.id, "fria", {"sections": {"notification": "Finanstilsynet 2026-12-01"}, "reviewer": "Compliance"})
    s = svc.set_artefact_status(s.id, "fria", "approved")
    a = s.artefacts["fria"]
    assert a.approved_by == "test" and a.review_due
    assert obligation(s, "AIA-ART27").status == "implemented"
    with pytest.raises(ValueError, match="godkendt"):
        svc.update_artefact(s.id, "fria", {"sections": {"process": "x"}})
    s = svc.set_artefact_status(s.id, "fria", "draft", "Ny modelversion")
    assert s.artefacts["fria"].approved_at is None
    actions = [e["action"] for e in svc.store.events(s.id)]
    assert actions.count("artefact.status") == 3 and "artefact.created" in actions


def test_requirement_needs_all_documents(svc, make_system, load_example):
    s = make_system(load_example("tae-sagsbehandling.yaml"))
    s = svc.create_artefact(s.id, "dora_roi")
    s = svc.create_artefact(s.id, "dora_exit")
    s = approve(svc, s, "dora_roi")
    assert s.artefacts["dora_roi"].status == "approved"
    # specs/011 (R2-16): exitstrategien er et særskilt krav for kritiske eller vigtige funktioner (art. 28(8))
    assert obligation(s, "DORA-ART28-8").status != "implemented"   # exitstrategien mangler
    s = approve(svc, s, "dora_exit")
    assert obligation(s, "DORA-ART28-8").status == "implemented"


def test_register_has_no_review_step(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    s = svc.create_artefact(s.id, "ropa")
    assert A.transitions(A.get_type("ropa"))["draft"] == {"approved"}
    probs = A.problems_for(s, s.artefacts["ropa"], "approved")
    assert any("Slettefrister" in p for p in probs) and any("Fortegnelsesreference" in p for p in probs)
    s = approve(svc, s, "ropa")
    assert A.status_labels(A.get_type("ropa"))[s.artefacts["ropa"].status] == "Overført til fortegnelsen"
    assert obligation(s, "GDPR-ART30").status == "implemented"


# ---------------------------------------------------------------- specs/023 slettefrister
def _retention(s):
    return A.suggest(next(x for x in A.get_type("ropa")["sections"] if x["id"] == "retention"), s)


def test_retention_template_follows_the_system(make_system, load_example):
    high = make_system(load_example("tae-helbredsvurdering.yaml"))
    assert high.classification.facts["ai_act.risk_class"] == "high"
    text = _retention(high)
    parts = [p.split(":")[0] for p in text.split("; ")]
    assert parts[:3] == ["Input (oplysninger, systemet bruger)", "Output (systemets forslag og svar)", "Logs"]
    assert "mindst 6 måneder (AI Act art. 26(6))" in text
    chat = make_system(load_example("pensionsraadgiver-chat.yaml"))
    assert chat.classification.facts["ai_act.risk_class"] != "high"
    assert "Logs: [angiv frist]" in _retention(chat) and "26(6)" not in _retention(chat)
    assert "Trænings- og kalibreringsdata" not in _retention(chat)       # købt tjeneste, ikke tilpasset
    own = make_system(load_example("levetidsmodel.yaml"))
    assert "Trænings- og kalibreringsdata" in _retention(own)            # egenudviklet model


def test_unfilled_template_blocks_approval(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    s = svc.create_artefact(s.id, "ropa")
    s = svc.update_artefact(s.id, "ropa", {"sections": {"ropa_ref": "R-17"}})
    probs = A.problems_for(s, s.artefacts["ropa"], "approved")
    assert "'Slettefrister': 5 felter med [angiv …] er ikke udfyldt" in probs
    with pytest.raises(ValueError):
        svc.set_artefact_status(s.id, "ropa", "approved")
    filled = "Input: 10 år efter sagens afslutning; Output: som sagen; Logs: 1 år; Træningsdata: til modellen udfases"
    s = svc.update_artefact(s.id, "ropa", {"sections": {"retention": filled}})
    assert not any("Slettefrister" in p for p in A.problems_for(s, s.artefacts["ropa"], "approved"))


def test_first_match_is_still_default():
    """Uden `value_mode: all` bruges stadig kun den første matchende variant."""
    sec = {"value": [{"text": "A"}, {"text": "B"}]}
    assert A.suggest(sec, None, ctx={}) == "A"
    assert A.suggest({**sec, "value_mode": "all"}, None, ctx={}) == "A; B"


# ---------------------------------------------------------------- eksport og integration
def test_csv_export_for_excel(svc, make_system, load_example):
    s1 = make_system(load_example("levetidsmodel.yaml"))
    s1 = svc.create_artefact(s1.id, "ropa")
    s1 = svc.update_artefact(s1.id, "ropa", {"sections": {"retention": "5 år; efter\nophør"}})
    s2 = make_system(load_example("tae-sagsbehandling.yaml"))
    svc.create_artefact(s2.id, "ropa")
    csv = A.export_all(svc.store.list(), "ropa")
    assert csv.startswith("﻿Behandlingsaktivitet;")
    assert csv.count("\r\n") >= 3 and '"5 år; efter\nophør"' in csv
    tsv = A.to_tsv(A.row(s1, "ropa")[1])
    assert "\n" not in tsv and "5 år; efter ophør" in tsv



def test_csv_and_tsv_neutralise_formulas():
    """specs/020: fritekst, der begynder som en formel, må ikke blive udført, når eksporten åbnes i et regneark."""
    dangerous = ['=HYPERLINK("http://x","klik")', "+1+1", "-2+3", "@SUM(A1)", "\t=1", "\r=1"]
    import csv as csv_mod
    import io
    text = A.to_csv(["=Overskrift", "Normal"], [[v, "almindelig tekst"] for v in dangerous])
    rows = list(csv_mod.reader(io.StringIO(text.lstrip("\ufeff"), newline=""), delimiter=";"))
    assert rows[0] == ["'=Overskrift", "Normal"]
    assert [r[0] for r in rows[1:]] == ["'" + v for v in dangerous]
    assert all(r[1] == "almindelig tekst" for r in rows[1:])   # ufarlige celler er uændrede
    assert A.to_tsv(["=1+1", "5 år", "-"]) == "'=1+1\t5 år\t'-"
    assert A.to_tsv(["  =1"]) == "'=1"   # blanktegn foran hjælper ikke – fjernes før tjekket

def test_decision_focus_gets_status_only(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    s = svc.create_artefact(s.id, "fria")
    asset = build_payload(s, "decision_focus")["asset"]
    assert asset["fria_status"] == "draft" and asset["fria_id"] == s.artefacts["fria"].id
    assert "exit_strategy_status" not in asset
    assert "process" not in str(asset.keys())


def test_report_lists_documents(svc, make_system, load_example):
    from ai_governance.report import render
    s = make_system(load_example("tae-sagsbehandling.yaml") | {"sii_outsourcing": "yes", "sii_critical_function": "yes"})
    s = svc.create_artefact(s.id, "sii_outsourcing")
    md = render(s)
    assert "**Outsourcing**" in md and "OUTS-" in md and "**Exitstrategi** (DORA art. 28(8); RTS om IKT-tredjepartspolitik): **ikke oprettet**" in md


def test_documents_api(tmp_path, load_example):
    c = TestClient(create_app(str(tmp_path / "d.db")), headers={"X-Requested-With": "aigov"})
    sid = c.post("/api/systems").json()["system"]["id"]
    c.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("tae-sagsbehandling.yaml")})
    st = c.get(f"/api/systems/{sid}").json()
    assert {"dpia", "ropa", "dora_exit"} <= {d["type"] for d in st["documents"]}
    r = c.get(f"/api/systems/{sid}/documents/ropa").json()
    assert r["artefact"] is None and r["triggered"] and r["steps"] == ["draft", "approved"]
    assert any(x["suggestion"] for x in r["sections"])
    r = c.post(f"/api/systems/{sid}/documents/ropa").json()
    assert r["artefact"]["id"].startswith("ROPA-") and r["row"]["tsv"].count("\t") == len(r["row"]["header"]) - 1
    assert c.patch(f"/api/systems/{sid}/documents/ropa", json={"sections": {"bogus": "x"}}).status_code == 400
    r = c.post(f"/api/systems/{sid}/documents/ropa/status", json={"status": "approved"})
    assert r.status_code == 400 and "Slettefrister" in r.json()["detail"]
    assert c.get(f"/api/systems/{sid}/documents/fria").json()["triggered"] is False
    assert c.post(f"/api/systems/{sid}/documents/fria").status_code == 400
    assert c.get(f"/api/systems/{sid}/documents/nope").status_code == 404
    assert c.get(f"/api/systems/{sid}/documents/dora_exit/export.md").status_code == 404
    md = c.get(f"/api/systems/{sid}/documents/ropa/export.md")
    assert md.status_code == 200 and "| Formål |" in md.text
    csv = c.get(f"/api/systems/{sid}/documents/ropa/export.csv")
    assert csv.headers["content-type"].startswith("text/csv") and "ROPA-" in csv.headers["content-disposition"]
    assert c.get("/api/documents/ropa/export.csv").text.count("\r\n") == 2
    assert c.post(f"/api/systems/{sid}/archive", json={"confirm": True, "reason": "Test"}).status_code == 200
    assert c.patch(f"/api/systems/{sid}/documents/ropa", json={"sections": {"retention": "x"}}).status_code == 409
    assert c.get(f"/api/systems/{sid}/documents/ropa").status_code == 200       # læsbart efter arkivering
    assert c.get("/api/documents/ropa/export.csv").text.count("\r\n") == 1      # arkiverede udelades


def test_every_document_field_has_guidance():
    for t in A.types().values():
        for s in t["sections"]:
            assert s.get("guidance"), (t["id"], s["id"])
    for s in knowledge.dpia_template()["sections"]:
        assert s.get("guidance"), s["id"]
