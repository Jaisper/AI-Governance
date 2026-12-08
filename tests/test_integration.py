"""US3 – mapping, dataminimering (SC-003), idempotens (SC-005), fil-eksport."""
import json

from ai_governance import knowledge
from ai_governance.connectors.aris import ArisConnector
from ai_governance.connectors.base import Connector
from ai_governance.connectors.decision_focus import DecisionFocusConnector
from ai_governance.mapping import build_payload
from ai_governance.sync import sync


def test_servicenow_payload_only_mapped_fields(make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    p = build_payload(s, "servicenow")
    allowed = set(knowledge.data_ownership()["servicenow"]["fields"])
    assert set(p["record"]) <= allowed
    blob = json.dumps(p, ensure_ascii=False)
    for secret in ("familiehistorik", "lægekonsulent", "afslagsrater"):
        assert secret not in blob  # træningsdata, tilsyn, overvågning bliver i store
    assert p["record"]["u_ai_act_risk_class"] == "high"
    assert p["relations"] == [{"type": "Depends on::Used by", "to": "Tegning af forsikringsdækninger"}]


def test_decision_focus_one_assessment_per_obligation(make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    p = build_payload(s, "decision_focus")
    assert len(p["requirement_assessments"]) == len(s.obligations)
    assert p["asset"]["external_ref"] == s.id
    assert p["asset"]["key_function"] == "actuarial"
    assert p["asset"]["insurance_lines"] == ["death", "disability", "critical_illness"]


def test_aris_control_points(make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    p = build_payload(s, "aris")
    assert {c["type"] for c in p["required_control_points"]} == {"human_oversight", "manual_fallback"}
    assert p["process_links"] == ["P-TEG-020 Helbredsvurdering"]


class FakeConnector(Connector):
    name = "fake"

    def __init__(self):
        self.calls = 0

    def upsert(self, payload, external_id):
        self.calls += 1
        return external_id or "EXT-1"


def test_sync_dry_run_then_idempotent(svc, make_system, load_example):
    s = make_system(load_example("pensionsraadgiver-chat.yaml"))
    fake = FakeConnector()
    assert sync(svc.store, s.id, "servicenow", apply=False, connector=fake).action == "dry_run"
    assert fake.calls == 0
    assert sync(svc.store, s.id, "servicenow", apply=True, connector=fake).action == "created"
    assert sync(svc.store, s.id, "servicenow", apply=True, connector=fake).action == "skipped_unchanged"
    assert fake.calls == 1
    svc.record_answers(s.id, {"description": "Ny beskrivelse"})
    assert sync(svc.store, s.id, "servicenow", apply=True, connector=fake).action == "updated"
    assert svc.store.get(s.id).external_refs["servicenow"] == "EXT-1"


def test_file_exports(tmp_path, make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    df = DecisionFocusConnector(cfg={"mode": "file"}).export_files(build_payload(s, "decision_focus"), tmp_path)
    ar = ArisConnector(cfg={"mode": "file"}).export_files(build_payload(s, "aris"), tmp_path)
    for f in df + ar:
        assert f.exists() and f.stat().st_size > 0
    assert "AIA-ART9" in df[1].read_text(encoding="utf-8-sig")
