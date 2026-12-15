"""Feature 002 – JSON-API (SC-103)."""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from ai_governance.connectors.base import Connector, NotConfigured  # noqa: E402
from ai_governance.intake.agent import AgentUnavailable  # noqa: E402
from ai_governance.web.app import create_app  # noqa: E402


class FakeConn(Connector):
    def __init__(self):
        self.calls = 0

    def lookup(self, query):
        return [{"ref": "sn1", "name": "Kundeassistent web", "owner": "ks.chef"}]

    def prefill(self, ref):
        return {"system_name": "Kundeassistent web", "system_owner": "ks.chef"}

    def upsert(self, payload, external_id):
        self.calls += 1
        return "EXT-9"


class FakeAgent:
    def __init__(self, svc, system_id):
        self.svc, self.sid = svc, system_id

    def start(self):
        return ["Hej! Hvad hedder systemet?"]

    def send(self, text):
        self.svc.record_answers(self.sid, {"system_name": text})
        return [f"Tak – jeg har registreret {text}."]


@pytest.fixture
def client(tmp_path):
    fake = FakeConn()
    app = create_app(str(tmp_path / "w.db"), connector_factory=lambda name: fake, agent_factory=FakeAgent)
    c = TestClient(app, headers={"X-Requested-With": "aigov"})
    c.fake = fake
    return c


def new(client):
    return client.post("/api/systems").json()["system"]["id"]


def test_index_and_meta(client):
    assert "AI Governance" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    m = client.get("/api/meta").json()
    assert set(m["areas"]) == {"inventory", "ai_act", "dora", "gdpr", "sector"}
    q = {x["id"]: x for x in m["questions"]}
    assert q["system_name"]["destinations"] == ["servicenow", "decision_focus", "aris"]
    assert q["training_data_sources"]["destinations"] == []  # bliver i store
    assert all(s["description"] and s["informs"] for s in m["sections"])
    assert all(x["informs"] for x in m["questions"])


def test_answer_flow_conditional_and_errors(client, load_example):
    sid = new(client)
    st = client.get(f"/api/systems/{sid}").json()
    assert st["next_step"] == "registrering" and "vendor" not in st["applicable"]
    st = client.patch(f"/api/systems/{sid}/answers", json={"answers": {"sourcing": "saas"}}).json()
    assert "vendor" in st["applicable"]
    st = client.patch(f"/api/systems/{sid}/answers", json={"answers": {"sourcing": "forkert"}}).json()
    assert st["errors"] and st["system"]["answers"]["sourcing"]["value"] == "saas"
    st = client.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("pensionsraadgiver-chat.yaml")}).json()
    assert st["next_step"] == "vurdering" and st["completeness"] == 1.0
    assert st["classification"]["facts"]["ai_act.risk_class"] == "limited"
    assert {o["area"] for o in st["obligations"]} >= {"ai_act", "dora", "gdpr"}


def test_clear_answer_is_audited(client):
    sid = new(client)
    client.patch(f"/api/systems/{sid}/answers", json={"answers": {"monitoring": "Dashboards"}})
    st = client.patch(f"/api/systems/{sid}/answers", json={"answers": {"monitoring": None}}).json()
    assert "monitoring" not in st["system"]["answers"]
    ev = client.get(f"/api/systems/{sid}/audit").json()["events"]
    assert any(e["payload"].get("changes", {}).get("monitoring", {}).get("cleared") for e in ev)


def test_lookup_prefill_confirm(client):
    sid = new(client)
    assert client.get("/api/lookup/servicenow", params={"q": "Kunde"}).json()["candidates"][0]["ref"] == "sn1"
    st = client.post(f"/api/systems/{sid}/prefill", json={"system": "servicenow", "ref": "sn1"}).json()
    assert st["system"]["answers"]["system_owner"]["confirmed"] is False
    assert "system_owner" in st["sections"][0]["unconfirmed"]
    st = client.post(f"/api/systems/{sid}/confirm", json={"question_ids": ["system_owner"]}).json()
    assert st["system"]["answers"]["system_owner"]["confirmed"] is True
    assert client.get("/api/lookup/ukendt", params={"q": "x"}).status_code == 400


def test_lookup_not_configured_returns_503(tmp_path):
    class Down(Connector):
        def lookup(self, q):
            raise NotConfigured("ServiceNow er ikke konfigureret")
    c = TestClient(create_app(str(tmp_path / "d.db"), connector_factory=lambda n: Down()), headers={"X-Requested-With": "aigov"})
    assert c.get("/api/lookup/servicenow", params={"q": "x"}).status_code == 503


def test_obligation_status_and_library(client, load_example):
    sid = new(client)
    client.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("tae-helbredsvurdering.yaml")})
    st = client.patch(f"/api/systems/{sid}/obligations/AIA-ART14-P", json={"status": "implemented", "evidence_ref": "DF-CTRL-1"}).json()
    assert next(o for o in st["obligations"] if o["requirement_id"] == "AIA-ART14-P")["status"] == "implemented"
    assert client.patch(f"/api/systems/{sid}/obligations/AIA-ART14-P", json={"status": "x"}).status_code == 400
    assert client.patch(f"/api/systems/{sid}/obligations/FINDES-IKKE", json={"status": "open"}).status_code == 404
    lib = client.get("/api/requirements").json()
    art14 = next(r for r in lib["items"] if r["id"] == "AIA-ART14-P")
    assert art14["applies_to"] == 1 and lib["systems"] == 1


def test_portfolio_kpis(client, load_example):
    for ex in ("tae-helbredsvurdering.yaml", "pensionsraadgiver-chat.yaml"):
        sid = new(client)
        client.patch(f"/api/systems/{sid}/answers", json={"answers": load_example(ex)})
    new(client)
    d = client.get("/api/systems").json()
    assert d["kpi"]["total"] == 3 and d["kpi"]["high_or_prohibited"] == 1 and d["kpi"]["incomplete"] == 1
    assert d["kpi"]["out_of_sync"] == 3


def test_integration_and_sync_requires_confirm(client, load_example):
    sid = new(client)
    client.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("tae-helbredsvurdering.yaml")})
    integ = client.get(f"/api/systems/{sid}/integration").json()
    assert integ["targets"]["servicenow"]["status"] == "never"
    assert integ["targets"]["aris"]["control_points"]
    assert "training_data_sources" in integ["governance_store"]["store_only_answers"]
    assert client.post(f"/api/systems/{sid}/sync/servicenow", json={}).status_code == 400
    r = client.post(f"/api/systems/{sid}/sync/servicenow", json={"confirm": True}).json()
    assert r["action"] == "created" and r["integration"]["targets"]["servicenow"]["status"] == "current"
    client.patch(f"/api/systems/{sid}/answers", json={"answers": {"description": "Ændret"}})
    assert client.get(f"/api/systems/{sid}").json()["sync"]["servicenow"] == "changed"


def test_chat_and_unavailable(client, tmp_path):
    sid = new(client)
    r = client.post(f"/api/systems/{sid}/chat", json={}).json()
    assert r["replies"] == ["Hej! Hvad hedder systemet?"]
    r = client.post(f"/api/systems/{sid}/chat", json={"message": "Robo-rådgiver"}).json()
    assert r["state"]["system"]["name"] == "Robo-rådgiver"

    def unavailable(svc, sid):
        raise AgentUnavailable("Claude API er ikke konfigureret")
    c = TestClient(create_app(str(tmp_path / "u.db"), agent_factory=unavailable), headers={"X-Requested-With": "aigov"})
    sid2 = c.post("/api/systems").json()["system"]["id"]
    assert c.post(f"/api/systems/{sid2}/chat", json={}).status_code == 503


def test_report_audit_verify_and_404(client, load_example):
    sid = new(client)
    client.patch(f"/api/systems/{sid}/answers", json={"answers": load_example("tae-helbredsvurdering.yaml")})
    rep = client.get(f"/api/systems/{sid}/report.md")
    assert rep.status_code == 200 and "AI-dossier" in rep.text
    assert client.get("/api/audit/verify").json()["ok"] is True
    assert client.get("/api/systems/AIS-FINDESIKKE").status_code == 404


def test_actor_from_sso_header(client):
    sid = client.post("/api/systems", headers={"X-Remote-User": "jens.hansen"}).json()["system"]["id"]
    ev = client.get(f"/api/systems/{sid}/audit").json()["events"]
    assert ev[0]["actor"] == "jens.hansen"


def test_meta_title_from_settings(client):
    m = client.get("/api/meta").json()
    assert (m["title"], m["subtitle"]) == ("AI Governance", "AI Control Tower")


def test_fastapi_routes_come_from_route_table(tmp_path):
    """specs/019 FR-3: FastAPI og browser-demoen har præcis de samme API-ruter (én rutetabel)."""
    from ai_governance.web.api import _ROUTES
    app = create_app(str(tmp_path / "r.db"))
    served = {(m, r.path) for r in app.routes if r.path.startswith("/api/") for m in getattr(r, "methods", ())}
    assert served == {(r.method, r.pattern) for r in _ROUTES}
    assert len(_ROUTES) == len({(r.method, r.pattern) for r in _ROUTES}), "Dobbelt rute i _ROUTES"


def test_downloads_and_bad_json(client):
    sid = client.post("/api/systems").json()["system"]["id"]
    r = client.get(f"/api/systems/{sid}/report.md")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/markdown")
    assert r.headers["content-disposition"] == f'attachment; filename="{sid}-dossier.md"'
    r = client.patch(f"/api/systems/{sid}/answers", content=b"[1, 2]", headers={"Content-Type": "application/json"})
    assert r.status_code == 422
    r = client.patch(f"/api/systems/{sid}/answers", content=b"{ikke json", headers={"Content-Type": "application/json"})
    assert r.status_code == 422


def test_es_modules_are_served_with_versioned_imports(client):
    """specs/019 FR-4: importerne mellem ES-modulerne bærer samme version som index.html (cache-busting)."""
    import re
    index = client.get("/").text
    version = re.search(r'static/app\.js\?v=(\w+)', index).group(1)
    app_js = client.get(f"/static/app.js?v={version}")
    assert app_js.status_code == 200 and "javascript" in app_js.headers["content-type"]
    imports = re.findall(r'from "(\.[^"]+)"', app_js.text)
    assert imports and all(i.endswith(f"?v={version}") for i in imports)
    core = client.get(f"/static/js/core.js?v={version}")
    assert core.status_code == 200 and "export async function api" in core.text
    assert client.get("/static/js/findes-ikke.js").status_code == 404
    assert client.get("/static/app.css").status_code == 200
