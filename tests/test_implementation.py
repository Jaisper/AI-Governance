"""Feature 024 – kravimplementering: vejledning pr. krav, evidens og begrundelse, opgaver og eksport."""
import csv
import io
import json

import pytest
from fastapi.testclient import TestClient
from test_artefacts import approve, obligation

from ai_governance import implementation as impl
from ai_governance import knowledge
from ai_governance.mapping import build_payload
from ai_governance.views import state as system_state
from ai_governance.web.api import _ROUTES
from ai_governance.web.app import create_app


def test_every_owner_system_has_guidance():
    """FR-1: alle målsystemer, et krav kan ejes i, har hvor/hvem/trin/evidens."""
    systems = impl.guide()["systems"]
    owners = {r.system_of_record for r in knowledge.requirements()}
    assert owners <= set(systems)
    for k, v in systems.items():
        assert v["title"] and v["description"] and v["summary"] and v["guidance"] and v["label"], k


def test_requirement_overrides_point_to_existing_requirements():
    """FR-1: en tekst for et enkelt krav skal pege på et krav, der findes, og ligge i kravets eget system."""
    reqs = {r.id: r for r in knowledge.requirements()}
    for rid, g in (impl.guide().get("requirements") or {}).items():
        assert rid in reqs, rid
        assert set(g) <= {"description", "summary", "guidance"}, rid


def test_for_obligation_lists_documents_that_satisfy(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    i = impl.for_obligation(obligation(s, "GDPR-ART30"))
    assert i["system"] == obligation(s, "GDPR-ART30").system_of_record and i["steps"] and i["evidence_label"]
    assert "Art. 30-input" in i["documents"]
    st = system_state(svc.store, s)
    assert all(o["implementation"]["where"] for o in st["obligations"])


def test_implemented_requires_evidence_and_not_applicable_requires_note(svc, make_system, load_example):
    """FR-2/FR-3: Implementeret kræver en henvisning, Ikke relevant en begrundelse."""
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    with pytest.raises(ValueError, match="evidensen"):
        svc.set_obligation_status(s.id, "AIA-ART14-P", "implemented")
    with pytest.raises(ValueError, match="Begrund"):
        svc.set_obligation_status(s.id, "AIA-ART14-P", "not_applicable")
    s = svc.set_obligation_status(s.id, "AIA-ART14-P", "implemented", evidence_ref="DF-CTRL-1042", note="Kontrol testet")
    o = obligation(s, "AIA-ART14-P")
    assert (o.evidence_ref, o.status_note) == ("DF-CTRL-1042", "Kontrol testet")
    assert any(json.loads(e["payload"]).get("evidence_ref") == "DF-CTRL-1042" for e in svc.store.events(s.id))
    # Bevares ved genberegning og sendes til Decision Focus
    s = svc.record_answers(s.id, {"monitoring": "Ugentlig overvågning"})[0]
    assert obligation(s, "AIA-ART14-P").evidence_ref == "DF-CTRL-1042"
    df = {a["requirement_id"]: a for a in build_payload(s, "decision_focus")["requirement_assessments"]}
    assert df["AIA-ART14-P"]["evidence_ref"] == "DF-CTRL-1042" and df["AIA-ART14-P"]["status_note"] == "Kontrol testet"
    # Tilbage til Åben fjerner henvisningen; I gang beholder den
    s = svc.set_obligation_status(s.id, "AIA-ART14-P", "in_progress")
    assert obligation(s, "AIA-ART14-P").evidence_ref == "DF-CTRL-1042"
    s = svc.set_obligation_status(s.id, "AIA-ART14-P", "open")
    assert obligation(s, "AIA-ART14-P").evidence_ref is None


def test_document_approval_sets_evidence_ref(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    s = svc.create_artefact(s.id, "ropa")
    s = approve(svc, s, "ropa")
    o = obligation(s, "GDPR-ART30")
    assert o.status == "implemented" and o.evidence_ref == s.artefacts["ropa"].id


def test_tasks_count_open_and_in_progress(svc, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    before = {t["system"]: t for t in impl.tasks(s)}
    o = next(o for o in s.obligations if o.applicability == "current" and o.status == "open")
    s = svc.set_obligation_status(s.id, o.requirement_id, "in_progress")
    after = {t["system"]: t for t in impl.tasks(s)}
    k = o.system_of_record
    assert after[k]["open"] == before[k]["open"] - 1 and after[k]["in_progress"] == before[k]["in_progress"] + 1
    assert set(after) == set(impl.guide()["systems"])


def test_export_csv_route(tmp_path, load_example):
    """FR-5: CSV over hele inventaret; ?aabne=1 giver kun åbne og igangværende."""
    assert any(r.pattern == "/api/obligations/export.csv" for r in _ROUTES)
    c = TestClient(create_app(str(tmp_path / "e.db")), headers={"X-Requested-With": "aigov"})
    sid = c.post("/api/systems").json()["system"]["id"]
    c.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("tae-helbredsvurdering.yaml")})
    assert c.patch(f"/api/systems/{sid}/obligations/AIA-ART14-P", json={"status": "implemented"}).status_code == 400
    c.patch(f"/api/systems/{sid}/obligations/AIA-ART14-P", json={"status": "implemented", "evidence_ref": "DF-1"})
    r = c.get("/api/obligations/export.csv")
    assert r.status_code == 200
    rows = list(csv.reader(io.StringIO(r.text.lstrip("﻿")), delimiter=";"))
    assert rows[0] == impl.EXPORT_HEADER
    assert any(x[3] == "AIA-ART14-P" and x[5] == "Implementeret" and x[9] == "DF-1" for x in rows[1:])
    open_rows = list(csv.reader(io.StringIO(c.get("/api/obligations/export.csv", params={"aabne": "1"}).text.lstrip("﻿")), delimiter=";"))
    assert len(open_rows) < len(rows) and all(x[5] in ("Åben", "I gang") for x in open_rows[1:])
