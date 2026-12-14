"""Feature 004 – transportuafhængig API og browser-demo (køres her med CPython)."""
import json

from ai_governance.store import Store
from ai_governance.web.api import GovernanceApi, dispatch
from ai_governance.web.demo import Demo


def call(demo, method, url, body=None):
    r = json.loads(demo.handle(method, url, json.dumps(body) if body is not None else None))
    return r["status"], r["data"]


def test_demo_seeds_reference_scenarios(tmp_path):
    d = Demo(str(tmp_path / "demo.db"))
    st, data = call(d, "GET", "/api/systems")
    assert st == 200
    names = {i["name"] for i in data["items"]}
    assert {"Helbredsvurdering ved tegning v2", "TAE-sagsassistent", "Pensionsassistent", "Levetidsmodel 2026", "Fastholdelsesmodel"} <= names
    assert data["kpi"]["high_or_prohibited"] == 1


def test_demo_full_flow_and_persistence(tmp_path):
    path = str(tmp_path / "demo.db")
    d = Demo(path)
    st, s = call(d, "POST", "/api/systems")
    sid = s["system"]["id"]
    st, s = call(d, "PATCH", f"/api/systems/{sid}/answers", {"answers": {"use_cases": ["underwriting_life_health"], "insurance_lines": ["disability"]}})
    assert st == 200 and "5c" in json.dumps(s)
    st, r = call(d, "POST", f"/api/systems/{sid}/sync/servicenow", {"confirm": True})
    assert st == 200 and r["action"] == "failed" and "ikke færdig" in r["message"]  # specs/009
    done = next(i["id"] for i in call(d, "GET", "/api/systems")[1]["items"] if i["name"] == "Levetidsmodel 2026")
    st, r = call(d, "POST", f"/api/systems/{done}/sync/servicenow", {"confirm": True})
    assert st == 200 and r["external_id"].startswith("demo:servicenow-")
    st, md = call(d, "GET", f"/api/systems/{sid}/report.md")
    assert st == 200 and md.startswith("# AI-dossier")
    st, v = call(d, "GET", "/api/audit/verify")
    assert v["ok"] is True
    # ny instans på samme fil = genindlæsning i browseren
    st, again = call(Demo(path), "GET", f"/api/systems/{sid}")
    assert st == 200 and again["system"]["id"] == sid


def test_demo_unavailable_features_are_503(tmp_path):
    d = Demo(str(tmp_path / "demo.db"))
    sid = call(d, "GET", "/api/systems")[1]["items"][0]["id"]
    st, err = call(d, "POST", f"/api/systems/{sid}/chat", {})
    assert st == 503 and "demoen" in err["detail"]
    st, err = call(d, "GET", "/api/lookup/servicenow?q=Tegning")
    assert st == 503


def test_demo_reset(tmp_path):
    d = Demo(str(tmp_path / "demo.db"))
    call(d, "POST", "/api/systems")
    assert call(d, "GET", "/api/systems")[1]["kpi"]["total"] == 6
    d.reset()
    assert call(d, "GET", "/api/systems")[1]["kpi"]["total"] == 5


def test_dispatch_errors(tmp_path):
    api = GovernanceApi(Store(str(tmp_path / "x.db")))
    assert dispatch(api, "GET", "/api/systems/AIS-NOPE")[0] == 404
    assert dispatch(api, "GET", "/api/ukendt")[0] == 404
    sid = dispatch(api, "POST", "/api/systems")[1]["system"]["id"]
    assert dispatch(api, "POST", f"/api/systems/{sid}/sync/servicenow", {})[0] == 400
    assert dispatch(api, "PATCH", f"/api/systems/{sid}/obligations/AIA-ART4", {"status": "x"})[0] == 400


def test_frontend_routes_are_dispatchable():
    """Alle API-stier i frontend skal findes i dispatch-tabellen (ellers virker de ikke i demoen)."""
    import re
    from pathlib import Path
    from ai_governance.web import api as api_mod
    js = "\n".join(f.read_text(encoding="utf-8") for f in sorted((Path(api_mod.__file__).parent / "static").rglob("*.js")))
    paths = set(re.findall(r'["`](/api/[^"`?]*)', js))
    assert paths
    for p in paths:
        concrete = re.sub(r"\$\{[^}]+\}", "X", p)
        assert any(r.rx.match(concrete) for r in api_mod._ROUTES), p
