"""specs/028 – driftslog (JSON, uden personoplysninger) og udtræk af data i revisionssporet."""
import io
import json

from fastapi.testclient import TestClient

from ai_governance import oplog
from ai_governance.cli import main
from ai_governance.store import Store
from ai_governance.web.app import create_app

H = {"X-Requested-With": "aigov", "X-Remote-User": "hemmelig.bruger"}


def _client(tmp_path):
    app = create_app(str(tmp_path / "l.db"))
    buf = io.StringIO()
    oplog.configure(buf)
    return TestClient(app, headers=H, raise_server_exceptions=False), buf


def _lines(buf):
    return [json.loads(line) for line in buf.getvalue().splitlines() if line.strip()]


def test_api_calls_are_logged_as_json_without_personal_data(tmp_path, load_example):
    c, buf = _client(tmp_path)
    sid = c.post("/api/systems").json()["system"]["id"]
    c.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("levetidsmodel.yaml")})
    r = c.get(f"/api/systems/{sid}?secret=CPR-1234")
    lines = _lines(buf)
    req = [x for x in lines if x["event"] == "http.request"]
    assert {x["route"] for x in req} >= {"/api/systems", "/api/systems/{system_id}", "/api/systems/{system_id}/answers"}
    last = req[-1]
    assert last["status"] == 200 and last["level"] == "info" and last["method"] == "GET"
    assert isinstance(last["duration_ms"], float) and last["request_id"] == r.headers["X-Request-ID"]
    raw = buf.getvalue()
    # Ingen bruger, ingen konkret sti, ingen query og intet indhold fra forespørgslen
    for secret in ("hemmelig.bruger", "CPR-1234", sid, "levetid"):
        assert secret not in raw, secret


def test_rejected_and_failing_calls_are_logged(tmp_path, monkeypatch):
    c, buf = _client(tmp_path)
    assert c.post("/api/systems", headers={"X-Requested-With": ""}).status_code == 403
    monkeypatch.setenv("AIGOV_REQUIRE_REMOTE_USER", "1")
    assert c.get("/api/systems", headers={"X-Remote-User": ""}).status_code == 401
    monkeypatch.delenv("AIGOV_REQUIRE_REMOTE_USER")
    assert c.get("/api/systems/AIS-FINDESIKKE").status_code == 404

    from ai_governance.web import api as api_mod

    def boom(self):
        raise RuntimeError("intern detalje med persondata")
    monkeypatch.setattr(api_mod.GovernanceApi, "list_systems", boom)
    assert c.get("/api/systems").status_code == 500
    lines = _lines(buf)
    rej = [x for x in lines if x["event"] == "http.rejected"]
    assert [(x["status"], x["reason"], x["level"]) for x in rej] == [(403, "csrf", "warning"), (401, "sso_missing", "warning")]
    nf = [x for x in lines if x["event"] == "http.request" and x["status"] == 404]
    assert nf and nf[0]["level"] == "warning" and nf[0]["route"] == "/api/systems/{system_id}"
    err = [x for x in lines if x["event"] == "http.error"]
    assert err and err[0]["error"] == "RuntimeError" and err[0]["level"] == "error"
    assert "intern detalje" not in buf.getvalue()


def test_static_files_are_not_logged_and_startup_is(tmp_path):
    buf = io.StringIO()
    oplog.configure(buf)
    c = TestClient(create_app(str(tmp_path / "s.db")), headers=H)
    c.get("/")
    lines = _lines(buf)
    assert [x["event"] for x in lines] == ["app.started"]
    assert lines[0]["version"] and lines[0]["rule_version"]


def test_downloads_are_logged_in_the_audit_trail(tmp_path, load_example):
    c, _ = _client(tmp_path)
    sid = c.post("/api/systems").json()["system"]["id"]
    c.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("levetidsmodel.yaml")})
    assert c.get(f"/api/systems/{sid}/report.md").status_code == 200
    assert c.get("/api/obligations/export.csv?aabne=1").status_code == 200
    store = Store(str(tmp_path / "l.db"))
    ev = [e for e in store.events() if e["action"] == "data.exported"]
    assert [(e["system_id"], e["actor"]) for e in ev] == [(sid, "hemmelig.bruger"), (None, "hemmelig.bruger")]
    p0, p1 = json.loads(ev[0]["payload"]), json.loads(ev[1]["payload"])
    assert p0["route"] == "/api/systems/{system_id}/report.md" and p0["format"] == "markdown"
    assert p1["format"] == "csv" and p1["only_open"] is True and p1["file"] == "krav-aabne.csv"
    assert store.verify_audit_chain()[0]


def test_cli_exports_are_logged(tmp_path, load_example, capsys):
    import yaml
    db = str(tmp_path / "c.db")
    ex = tmp_path / "x.yaml"
    ex.write_text(yaml.safe_dump(load_example("levetidsmodel.yaml"), allow_unicode=True), encoding="utf-8")
    assert main(["--db", db, "import", str(ex)]) == 0
    sid = capsys.readouterr().out.strip().split()[0].rstrip(":")
    assert main(["--db", db, "--actor", "cli.bruger", "report", sid, "--out", str(tmp_path / "r.md")]) == 0
    ev = [e for e in Store(db).events() if e["action"] == "data.exported"]
    assert len(ev) == 1 and ev[0]["actor"] == "cli.bruger" and json.loads(ev[0]["payload"])["command"] == "report"
