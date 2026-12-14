"""US4 (revisionsspor, dossier) og agent-værktøjer uden API-kald."""
import json

from ai_governance.connectors.base import Connector
from ai_governance.intake.tools import TOOL_DEFINITIONS, AgentToolbox
from ai_governance.report import render


def test_audit_chain_detects_tampering(svc, make_system, load_example):
    make_system(load_example("tae-helbredsvurdering.yaml"))
    ok, _ = svc.store.verify_audit_chain()
    assert ok
    with svc.store.conn:
        svc.store.conn.execute("UPDATE audit_events SET actor='hacker' WHERE seq=2")
    ok, msg = svc.store.verify_audit_chain()
    assert not ok and "2" in msg


def test_report_contains_key_sections(make_system, load_example):
    md = render(make_system(load_example("tae-helbredsvurdering.yaml")))
    for part in ("# AI-dossier: Helbredsvurdering ved tegning v2", "## Klassifikation og begrundelse", "AIA-ART27", "5c", "PEN-FAL3A-CHECK"):
        assert part in md


class FakeSN(Connector):
    def lookup(self, query):
        return [{"ref": "abc123", "name": "Kundeassistent web"}]

    def prefill(self, ref):
        return {"system_name": "Kundeassistent web", "system_owner": "ks.chef", "servicenow_ci": ref}


def test_agent_tools_flow(svc):
    s = svc.create()
    tb = AgentToolbox(svc, s.id, connector_factory=lambda name: FakeSN())
    out, err = tb.execute("lookup_external", {"system": "servicenow", "query": "Kunde"})
    assert not err and json.loads(out)["candidates"][0]["ref"] == "abc123"
    out, err = tb.execute("prefill_from_external", {"system": "servicenow", "ref": "abc123"})
    assert not err
    sys_ = svc.store.get(s.id)
    assert sys_.answers["system_owner"].confirmed is False and sys_.answers["system_owner"].source == "servicenow"
    out, err = tb.execute("confirm_answers", {"question_ids": ["system_owner"]})   # fjernet (specs/018 FR-2)
    assert err and svc.store.get(s.id).answers["system_owner"].confirmed is False
    out, err = tb.execute("record_answers", {"answers": [
        {"question_id": "sourcing", "value": "saas", "user_stated": True},
        {"question_id": "uses_gpai", "value": True, "user_stated": False},
    ]})
    assert not err
    sys_ = svc.store.get(s.id)
    assert sys_.answers["sourcing"].confirmed and not sys_.answers["uses_gpai"].confirmed
    q = json.loads(tb.execute("get_open_questions", {"limit": 3})[0])
    assert q["remaining"] > 0 and len(q["questions"]) == 3
    assert "uses_gpai" in q["unconfirmed_answers"]
    out, err = tb.execute("get_classification", {})
    assert not err and "rationale" in json.loads(out)
    assert any(e["action"].startswith("agent.tool.") for e in svc.store.events(s.id))


def test_agent_tool_error_is_reported(svc):
    s = svc.create()
    out, err = AgentToolbox(svc, s.id).execute("nonexistent", {})
    assert err


def test_tool_schemas_strict():
    for t in TOOL_DEFINITIONS:
        assert t["strict"] is True
        assert t["input_schema"]["additionalProperties"] is False
