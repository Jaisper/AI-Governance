"""specs/018 – sikkerhedsrettelser: sessioner pr. bruger, kun mennesker bekræfter, CSRF, headere, OpenAPI,
krav om SSO-bruger og forankring af revisionssporet."""
import json

import pytest
from fastapi.testclient import TestClient

from ai_governance.intake.agent import _confirm_in_cli
from ai_governance.intake.tools import TOOL_DEFINITIONS, AgentToolbox
from ai_governance.store import Store
from ai_governance.web import api as api_mod
from ai_governance.web.api import GovernanceApi
from ai_governance.web.app import create_app

OK = {"X-Requested-With": "aigov"}


@pytest.fixture(autouse=True)
def _no_reassess(monkeypatch):
    monkeypatch.setenv("AIGOV_REASSESS_ON_START", "0")


class FakeSession:
    """Assistent uden Claude: husker beskeder og hvem den blev oprettet for."""
    def __init__(self, service, system_id):
        self.actor, self.system_id, self.seen = service.actor, system_id, []

    def start(self):
        return [f"hej {self.actor}"]

    def send(self, text):
        self.seen.append(text)
        return [f"{self.actor}: {len(self.seen)}"]


# ---------------------------------------------------------------- FR-1 sessioner pr. bruger
def test_sessions_are_per_user_and_expire(tmp_path):
    api = GovernanceApi(Store(tmp_path / "s.db"), agent_factory=FakeSession, guide_answerer=lambda q: {})
    now = [1000.0]
    api.clock = lambda: now[0]
    sid = api.create("anna")["system"]["id"]
    assert api.chat(sid, {}, "anna")["replies"] == ["hej anna"]
    assert api.chat(sid, {"message": "x"}, "anna")["replies"] == ["anna: 1"]
    # en anden bruger på samme system får sin egen samtale – ikke Annas historik eller aktør
    assert api.chat(sid, {"message": "y"}, "bo")["replies"] == ["bo: 1"]
    assert set(api.sessions) == {(sid, "anna"), (sid, "bo")}
    # udløb efter inaktivitet
    now[0] += api_mod.SESSION_IDLE_SECONDS + 1
    assert api.chat(sid, {}, "anna")["replies"] == ["hej anna"]
    assert (sid, "bo") not in api.sessions


def test_session_cap_evicts_oldest(tmp_path, monkeypatch):
    monkeypatch.setattr(api_mod, "MAX_SESSIONS", 2)
    api = GovernanceApi(Store(tmp_path / "s.db"), agent_factory=FakeSession, guide_answerer=lambda q: {})
    t = [0.0]
    api.clock = lambda: t[0]
    sid = api.create("x")["system"]["id"]
    for user in ("a", "b", "c"):
        t[0] += 1
        api.chat(sid, {}, user)
    assert set(api.sessions) == {(sid, "b"), (sid, "c")}


def test_tool_calls_are_logged_with_the_sessions_user(svc):
    s = svc.create()
    from ai_governance.service import GovernanceService
    AgentToolbox(GovernanceService(svc.store, actor="bo"), s.id).execute("get_open_questions", {})
    ev = [e for e in svc.store.events(s.id) if e["action"].startswith("agent.tool.")]
    assert ev and ev[-1]["actor"] == "bo"


# ---------------------------------------------------------------- FR-2 kun mennesker bekræfter
def test_assistant_cannot_confirm(svc):
    assert "confirm_answers" not in {t["name"] for t in TOOL_DEFINITIONS}
    s = svc.create()
    svc.record_answers(s.id, {"system_owner": "ks.chef"}, source="servicenow")
    tb = AgentToolbox(svc, s.id)
    # gen-registrering som "brugerens svar" må ikke gøre et ubekræftet svar bekræftet
    out, err = tb.execute("record_answers", {"answers": [
        {"question_id": "system_owner", "value": "ks.chef", "user_stated": True},
        {"question_id": "sourcing", "value": "saas", "user_stated": True},
    ]})
    data = json.loads(out)
    assert not err and data["awaiting_user_confirmation"] == ["system_owner"]
    answers = svc.store.get(s.id).answers
    assert answers["system_owner"].confirmed is False
    assert answers["sourcing"].confirmed is True and answers["sourcing"].source == "agent"


def test_cli_asks_the_human_to_confirm(svc):
    s = svc.create()
    svc.record_answers(s.id, {"system_owner": "ks.chef"}, source="servicenow")
    out = []
    _confirm_in_cli(svc, s.id, lambda prompt: "n", out.append)
    assert svc.store.get(s.id).answers["system_owner"].confirmed is False
    _confirm_in_cli(svc, s.id, lambda prompt: "j", out.append)
    assert svc.store.get(s.id).answers["system_owner"].confirmed is True
    assert any("ks.chef" in line for line in out)


# ---------------------------------------------------------------- FR-3/4 CSRF og headere
def test_csrf_header_required_for_changes(tmp_path):
    c = TestClient(create_app(str(tmp_path / "c.db")))
    assert c.get("/api/systems").status_code == 200                   # læsning kræver ikke headeren
    r = c.post("/api/systems")
    assert r.status_code == 403 and "CSRF" in r.json()["detail"]
    assert c.post("/api/reassess", json={}).status_code == 403
    assert c.post("/api/systems", headers=OK).status_code == 200
    evil = {**OK, "Origin": "https://ond.example"}
    assert c.post("/api/systems", headers=evil).status_code == 403
    same = {**OK, "Origin": "http://testserver"}
    assert c.post("/api/systems", headers=same).status_code == 200


def test_security_headers_on_all_responses(tmp_path):
    c = TestClient(create_app(str(tmp_path / "h.db")))
    for path in ("/", "/api/meta", "/api/nope"):
        r = c.get(path)
        assert "script-src 'self'" in r.headers["content-security-policy"]
        assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
        assert r.headers["x-content-type-options"] == "nosniff"
        assert r.headers["x-frame-options"] == "DENY"
    assert c.post("/api/systems").headers["x-frame-options"] == "DENY"   # også på afvisninger


def test_frontend_sends_csrf_header():
    from pathlib import Path
    js = "\n".join(f.read_text(encoding="utf-8") for f in sorted((Path(api_mod.__file__).parent / "static").rglob("*.js")))
    assert '"X-Requested-With": "aigov"' in js


# ---------------------------------------------------------------- FR-5/6 OpenAPI og SSO
def test_openapi_closed_by_default(tmp_path, monkeypatch):
    c = TestClient(create_app(str(tmp_path / "o.db")))
    assert c.get("/api/docs").status_code == 404 and c.get("/openapi.json").status_code == 404
    monkeypatch.setenv("AIGOV_API_DOCS", "1")
    c = TestClient(create_app(str(tmp_path / "o2.db")))
    assert c.get("/api/docs").status_code == 200


def test_require_remote_user(tmp_path, monkeypatch):
    monkeypatch.setenv("AIGOV_REQUIRE_REMOTE_USER", "1")
    c = TestClient(create_app(str(tmp_path / "u.db")), headers=OK)
    assert c.get("/api/systems").status_code == 401
    assert c.get("/").status_code == 200                               # selve siden; API'et kræver bruger
    r = c.post("/api/systems", headers={"X-Remote-User": "anna"})
    assert r.status_code == 200
    ev = list(Store(tmp_path / "u.db").events(r.json()["system"]["id"]))
    assert ev[0]["actor"] == "anna"


# ---------------------------------------------------------------- FR-7 forankring
def test_anchor_detects_rewritten_chain(svc, tmp_path):
    import hashlib
    s = svc.create()
    svc.record_answers(s.id, {"system_name": "A"})
    head = svc.store.head()
    anchor = f"{head['seq']}:{head['hash']}"
    assert svc.store.verify_audit_chain(anchor=anchor)[0]
    svc.record_answers(s.id, {"system_name": "B"})
    assert svc.store.verify_audit_chain(anchor=anchor)[0]              # nye hændelser efter forankringen er fine
    # en angriber omskriver en hændelse og genberegner hele kæden – kæden alene ser intakt ud
    from ai_governance.store import GENESIS, _canonical
    conn = svc.store.conn
    conn.execute("UPDATE audit_events SET actor='mallory' WHERE seq=1")
    prev = GENESIS
    for row in conn.execute("SELECT * FROM audit_events ORDER BY seq").fetchall():
        body = _canonical({"ts": row["ts"], "system_id": row["system_id"], "actor": row["actor"],
                           "action": row["action"], "payload": json.loads(row["payload"]), "prev": prev})
        h = hashlib.sha256(body.encode()).hexdigest()
        conn.execute("UPDATE audit_events SET prev_hash=?, hash=? WHERE seq=?", (prev, h, row["seq"]))
        prev = h
    assert svc.store.verify_audit_chain()[0]
    ok, msg = svc.store.verify_audit_chain(anchor=anchor)
    assert not ok and "omskrevet" in msg
    assert not svc.store.verify_audit_chain(anchor="999:" + "0" * 64)[0]
    with pytest.raises(ValueError):
        svc.store.verify_audit_chain(anchor="nonsens")


def test_anchor_via_api_and_cli(tmp_path, capsys):
    from ai_governance import cli
    db = str(tmp_path / "a.db")
    c = TestClient(create_app(db), headers=OK)
    c.post("/api/systems")
    head = c.get("/api/audit/verify").json()["head"]
    anchor = f"{head['seq']}:{head['hash']}"
    assert c.get("/api/audit/verify", params={"anchor": anchor}).json()["ok"] is True
    assert c.get("/api/audit/verify", params={"anchor": "x"}).status_code == 400
    assert cli.main(["--db", db, "audit", "--head"]) == 0
    assert capsys.readouterr().out.strip() == anchor
    assert cli.main(["--db", db, "audit", "--verify", "--anchor", anchor]) == 0
    assert cli.main(["--db", db, "audit", "--verify", "--anchor", "1:" + "f" * 64]) == 2
