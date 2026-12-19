"""Feature 005 – arkivering i stedet for sletning."""
import pytest
from fastapi.testclient import TestClient

from ai_governance.cli import main
from ai_governance.report import render
from ai_governance.service import ArchivedError
from ai_governance.sync import sync
from ai_governance.web.app import create_app


def test_archive_keeps_history_and_blocks_changes(svc, make_system, load_example):
    s = make_system(load_example("levetidsmodel.yaml"))
    events_before = len(list(svc.store.events(s.id)))
    with pytest.raises(ValueError):
        svc.archive(s.id, "  ")
    a = svc.archive(s.id, "Projekt stoppet")
    assert a.archived.reason == "Projekt stoppet" and a.archived.by == svc.actor
    assert len(list(svc.store.events(s.id))) == events_before + 1
    assert list(svc.store.events(s.id))[-1]["action"] == "system.archived"
    assert svc.store.verify_audit_chain()[0]
    with pytest.raises(ArchivedError):
        svc.record_answers(s.id, {"monitoring": "x"})
    with pytest.raises(ArchivedError):
        svc.set_obligation_status(s.id, "PEN-MRM", "implemented")
    with pytest.raises(ArchivedError):
        svc.archive(s.id, "igen")
    assert sync(svc.store, s.id, "aris", apply=True).action == "failed"
    assert "**Arkiveret**" in render(svc.store.get(s.id))
    r = svc.restore(s.id)
    assert r.archived is None and r.answers == a.answers
    svc.record_answers(s.id, {"monitoring": "Kvartalsvis back-test"})
    with pytest.raises(ValueError):
        svc.restore(s.id)


def test_archive_api_flow(tmp_path, load_example):
    c = TestClient(create_app(str(tmp_path / "a.db")), headers={"X-Requested-With": "aigov"})
    sid = c.post("/api/systems").json()["system"]["id"]
    c.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("pensionsraadgiver-chat.yaml")})
    assert c.post(f"/api/systems/{sid}/archive", json={"reason": "Dublet"}).status_code == 400  # mangler confirm
    assert c.post(f"/api/systems/{sid}/archive", json={"confirm": True}).status_code == 400   # mangler begrundelse
    st = c.post(f"/api/systems/{sid}/archive", json={"confirm": True, "reason": "Dublet"}).json()
    assert st["system"]["archived"]["reason"] == "Dublet"
    lst = c.get("/api/systems").json()
    assert lst["kpi"]["total"] == 0 and lst["kpi"]["archived"] == 1 and lst["archived"][0]["id"] == sid
    assert all(r["applies_to"] == 0 for r in c.get("/api/requirements").json()["items"])
    assert c.patch(f"/api/systems/{sid}/answers", json={"answers": {"monitoring": "x"}}).status_code == 409
    assert c.patch(f"/api/systems/{sid}/obligations/AIA-ART4", json={"status": "implemented"}).status_code == 409
    assert c.post(f"/api/systems/{sid}/sync/aris", json={"confirm": True}).status_code == 409
    assert c.get(f"/api/systems/{sid}/report.md").status_code == 200       # dossier kan stadig læses
    events = c.get(f"/api/systems/{sid}/audit").json()["events"]
    assert [e["action"] for e in events[-2:]] == ["system.archived", "data.exported"]   # udtræk logges (specs/028)
    assert c.post(f"/api/systems/{sid}/restore", json={}).status_code == 200
    assert c.post(f"/api/systems/{sid}/restore", json={}).status_code == 409
    assert c.get("/api/systems").json()["kpi"]["total"] == 1


def test_archive_cli(tmp_path, capsys, load_example):
    db = str(tmp_path / "c.db")
    import yaml
    f = tmp_path / "x.yaml"
    f.write_text(yaml.safe_dump({"answers": load_example("levetidsmodel.yaml")}, allow_unicode=True), encoding="utf-8")
    assert main(["--db", db, "import", str(f)]) == 0
    sid = capsys.readouterr().out.split(":")[0].strip()
    assert main(["--db", db, "archive", sid, "--reason", "Erstattet"]) == 0
    capsys.readouterr()
    main(["--db", db, "list"])
    assert sid not in capsys.readouterr().out
    main(["--db", db, "list", "--archived"])
    assert sid in capsys.readouterr().out
    assert main(["--db", db, "archive", sid, "--reason", "igen"]) == 1
    assert main(["--db", db, "restore", sid]) == 0
