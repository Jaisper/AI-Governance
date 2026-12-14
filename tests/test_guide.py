"""Feature 008 – brugervejledning: indhold, søgning, API og AI-svar med vejledningen som eneste grundlag."""
import json
import re
import zipfile
from types import SimpleNamespace

import pytest

from ai_governance import guide
from ai_governance.intake.agent import AgentUnavailable
from ai_governance.store import Store
from ai_governance.web.api import GovernanceApi, dispatch


def test_every_section_has_title_and_subsections():
    secs = guide.sections()
    assert len(secs) >= 10
    ids = [s["id"] for s in secs]
    assert len(ids) == len(set(ids))
    assert ids[0] == "kom-i-gang"
    for s in secs:
        assert s["title"] and s["markdown"]
        sub_ids = [x["id"] for x in s["subsections"]]
        assert len(sub_ids) == len(set(sub_ids)), s["id"]


def test_internal_links_point_to_existing_sections():
    files = {s["file"] for s in guide.sections()} | {"README.md"}
    for s in guide.sections():
        for target in re.findall(r"\]\((\d\d-[a-z0-9-]+\.md)", s["markdown"]):
            assert target in files, (s["id"], target)


def test_screens_have_a_guide_section():
    """Kontekstlinks i webfladen skal pege på eksisterende afsnit."""
    from pathlib import Path
    from ai_governance.web import api as api_mod
    js = "\n".join(f.read_text(encoding="utf-8") for f in sorted((Path(api_mod.__file__).parent / "static").rglob("*.js")))
    mapping = re.search(r"const GUIDE_FOR = \{(.*?)\};", js, re.S).group(1)
    ids = {s["id"] for s in guide.sections()}
    for target in re.findall(r':\s*"([a-z-]+)"', mapping):
        assert target in ids, target


@pytest.mark.parametrize("question,expected", [
    ("Hvornår skal jeg lave en FRIA?", "faq"),
    ("art. 30 excel", "faq"),
    ("Hvad betyder governance-niveau?", "vurdering"),
    ("Kan jeg slette et system?", "faq"),
    ("DORA informationsregister", "dokumenter"),
    ("ServiceNow synkronisering", "integration"),
])
def test_search_finds_relevant_section(question, expected):
    hits = guide.search(question)
    assert hits and expected in {h["section"] for h in hits[:2]}, hits[:3]
    assert all(h["snippet"] for h in hits)


def test_search_handles_compounds_and_empty():
    assert guide.search("") == []
    assert guide.search("og i på") == []
    assert any(h["section"] == "dokumenter" for h in guide.search("behandlingsfortegnelse"))


def test_api_without_ai_still_returns_hits(tmp_path):
    def unavailable(q):
        raise AgentUnavailable("ikke konfigureret")
    api = GovernanceApi(Store(str(tmp_path / "g.db")), guide_answerer=unavailable)
    st, data = dispatch(api, "GET", "/api/guide")
    assert st == 200 and data["sections"][0]["id"] == "kom-i-gang"
    st, data = dispatch(api, "POST", "/api/guide/ask", {"question": "Hvornår skal jeg lave en DPIA?"})
    assert st == 200 and data["hits"] and data["ai"] == {"available": False, "reason": "ikke konfigureret"}
    assert dispatch(api, "POST", "/api/guide/ask", {"question": " "})[0] == 400
    # ai=false: kun søgning, AI kaldes ikke
    st, data = dispatch(api, "POST", "/api/guide/ask", {"question": "DPIA", "ai": False})
    assert "ai" not in data


def test_api_uses_answerer_and_never_sends_system_data(tmp_path):
    seen = []

    def fake(q):
        seen.append(q)
        return {"available": True, "answer": "Se afsnittet.", "sources": ["dpia"], "in_guide": True}
    api = GovernanceApi(Store(str(tmp_path / "g.db")), guide_answerer=fake)
    dispatch(api, "POST", "/api/systems")
    st, data = dispatch(api, "POST", "/api/guide/ask", {"question": "Hvad er en DPIA?"})
    assert data["ai"]["sources"] == ["dpia"]
    assert seen == ["Hvad er en DPIA?"]


class _FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.kwargs = None
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.kwargs = kw
        return SimpleNamespace(stop_reason="end_turn",
                               content=[SimpleNamespace(type="text", text=json.dumps(self.payload))])


def test_guide_assistant_grounds_on_guide_and_filters_sources():
    pytest.importorskip("anthropic")
    client = _FakeClient({"answer": "Lav en FRIA før ibrugtagning.", "sources": ["dokumenter", "opdigtet"], "in_guide": True})
    res = guide.GuideAssistant(client=client)("Hvornår skal jeg lave en FRIA?")
    assert res == {"available": True, "answer": "Lav en FRIA før ibrugtagning.", "sources": ["dokumenter"], "in_guide": True}
    kw = client.kwargs
    system = kw["system"]
    assert system[-1]["cache_control"] == {"type": "ephemeral"}  # hele vejledningen caches
    assert '<section id="dpia">' in system[-1]["text"]
    assert kw["messages"] == [{"role": "user", "content": "Hvornår skal jeg lave en FRIA?"}]
    assert kw["output_config"]["format"]["type"] == "json_schema"
    assert kw["thinking"] == {"type": "adaptive"}


def test_demo_has_guide_without_ai(tmp_path):
    from ai_governance.web.demo import Demo
    d = Demo(str(tmp_path / "demo.db"))
    r = json.loads(d.handle("POST", "/api/guide/ask", json.dumps({"question": "Hvordan arkiverer jeg et system?"})))
    assert r["status"] == 200 and r["data"]["hits"]
    assert r["data"]["ai"]["available"] is False and "demoen" in r["data"]["ai"]["reason"]


def test_pages_zip_contains_guide(tmp_path):
    import importlib.util
    from ai_governance.config import ROOT
    spec = importlib.util.spec_from_file_location("build_pages", ROOT / "scripts" / "build_pages.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    dest = tmp_path / "app.zip"
    mod.build_app_zip(dest)
    names = zipfile.ZipFile(dest).namelist()
    assert "docs/guide/01-kom-i-gang.md" in names


def _anchors():
    """Alle (afsnit, underafsnit) i vejledningen."""
    out = set()
    for s in guide.sections():
        out.add(s["id"])
        out |= {f'{s["id"]}/{x["id"]}' for x in s["subsections"]}
    return out


def test_card_and_field_links_point_to_existing_subsections():
    """'?'-links i webfladen (gq, DOC_GUIDE) må ikke pege på afsnit, der ikke findes."""
    from pathlib import Path
    from ai_governance.web import api as api_mod
    js = "\n".join(f.read_text(encoding="utf-8") for f in sorted((Path(api_mod.__file__).parent / "static").rglob("*.js")))
    sections = "|".join(s["id"] for s in guide.sections())
    targets = set(re.findall(rf'"((?:{sections})/[a-z0-9-]+)"', js))
    assert len(targets) >= 10
    missing = targets - _anchors()
    assert not missing, missing


def test_question_guide_links_exist():
    from ai_governance import knowledge
    linked = [q for q in knowledge.questionnaire().questions if q.guide]
    assert len(linked) >= 10
    anchors = _anchors()
    for q in linked:
        assert q.guide in anchors, (q.id, q.guide)


def test_index_assets_are_versioned():
    from ai_governance.web.assets import asset_version, versioned
    html = '<link rel="stylesheet" href="static/app.css"><script type="module" src="static/app.js"></script><script src="pyodide/pyodide.js"></script>'
    out = versioned(html, "abc123")
    assert 'href="static/app.css?v=abc123"' in out and 'src="static/app.js?v=abc123"' in out
    assert 'src="pyodide/pyodide.js"' in out
    from ai_governance.web import api as api_mod
    from pathlib import Path
    v = asset_version(Path(api_mod.__file__).parent / "static")
    assert len(v) == 10
