"""specs/017 – teknisk dokumentation: indhold, links, API og visning i appen som brugervejledningen."""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from ai_governance import guide
from ai_governance.config import ROOT
from ai_governance.web.app import create_app
from ai_governance.web.demo import Demo

TECH = ROOT / "docs" / "teknisk"


def test_chapters_load_with_titles_and_subsections():
    secs = guide.sections(guide.TECH_DIR)
    assert len(secs) == 11
    assert [s["order"] for s in secs] == list(range(1, 12))
    for s in secs:
        assert s["title"] and not re.match(r"^\d", s["title"]), s["title"]  # "01 – " fjernes fra titlen
        assert s["subsections"], s["id"]
    assert {"sikkerhed", "udviklingsforloeb", "vedligehold"} <= {s["id"] for s in secs}


def test_relative_links_resolve():
    for p in TECH.glob("*.md"):
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", p.read_text(encoding="utf-8")):
            if target.startswith("http"):
                continue
            assert (p.parent / target).resolve().exists(), (p.name, target)


def test_no_private_data_in_public_docs():
    text = "\n".join(p.read_text(encoding="utf-8") for p in TECH.glob("*.md")).lower()
    for bad in ("@gmail", "session_01", "/home/user", "scratchpad"):
        assert bad not in text, bad


def test_search_is_separate_from_guide():
    hits = guide.search("hash-kæde revisionsspor forankring", folder=guide.TECH_DIR)
    assert hits and hits[0]["section"] == "sikkerhed"
    tech_ids = {s["id"] for s in guide.sections(guide.TECH_DIR)}
    assert all(h["section"] not in tech_ids for h in guide.search("hash-kæde revisionsspor"))


def test_api_and_demo(tmp_path, monkeypatch):
    monkeypatch.setenv("AIGOV_REASSESS_ON_START", "0")
    c = TestClient(create_app(str(tmp_path / "t.db")), headers={"X-Requested-With": "aigov"})
    r = c.get("/api/tech-docs")
    assert r.status_code == 200 and len(r.json()["sections"]) == 11
    r = c.post("/api/tech-docs/search", json={"question": "backup gendannelse"})
    assert r.status_code == 200 and r.json()["hits"][0]["section"] == "drift"
    assert c.post("/api/tech-docs/search", json={"question": " "}).status_code == 400
    d = Demo(str(tmp_path / "demo.db"))
    out = json.loads(d.handle("GET", "/api/tech-docs", "{}"))
    assert out["status"] == 200 and len(out["data"]["sections"]) == 11


def test_menu_link_like_the_guide():
    static = Path(__file__).resolve().parents[1] / "src" / "ai_governance" / "web" / "static"
    index = (static / "index.html").read_text(encoding="utf-8")
    assert 'href="#/guide"' in index and 'href="#/teknisk"' in index
    js = "\n".join(f.read_text(encoding="utf-8") for f in sorted(static.rglob("*.js")))
    assert '"/api/tech-docs"' in js and '"/api/tech-docs/search"' in js


def test_pages_zip_contains_tech_docs(tmp_path):
    import importlib.util
    import zipfile
    spec = importlib.util.spec_from_file_location("build_pages", ROOT / "scripts" / "build_pages.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    dest = tmp_path / "app.zip"
    mod.build_app_zip(dest)
    names = zipfile.ZipFile(dest).namelist()
    assert "docs/teknisk/02-sikkerhed.md" in names
