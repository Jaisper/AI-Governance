"""specs/026 – versionsnummer, ændringslog og release notes."""
import importlib.util
import re
import tomllib
from pathlib import Path

import ai_governance

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("release_notes", ROOT / "scripts" / "release_notes.py")
rn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rn)


def test_version_is_the_same_everywhere():
    """pyproject, pakken og den øverste sektion i CHANGELOG.md angiver samme version."""
    py = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    top = re.search(r"^## (\d+\.\d+\.\d+) ", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M).group(1)
    assert py == ai_governance.__version__ == top


def test_every_source_file_belongs_to_a_review_package():
    """Alle kildefiler hører til en gennemgangspakke P1–P10, så release notes viser, hvilke risikoområder der er ændret."""
    src = [p.relative_to(ROOT).as_posix() for p in (ROOT / "src" / "ai_governance").rglob("*")
           if p.is_file() and "__pycache__" not in p.parts]
    unmapped = [f for f in src if not rn.area(f)[0].startswith("P")]
    assert not unmapped, unmapped


def test_review_packages_are_documented_in_chapter_11():
    """Pakkernes Python-filer står i tabellen i kapitel 11."""
    text = (ROOT / "docs" / "teknisk" / "11-kodegennemgang.md").read_text(encoding="utf-8")
    for key, _, patterns in rn.AREAS:
        if not key.startswith("P"):
            continue
        for p in patterns:
            if p.endswith(".py") and "__init__" not in p:
                name = p.removeprefix("src/ai_governance/")
                assert f"`{name}`" in text or f"`{name.split('/')[-1]}`" in text, (key, name)


def test_render_groups_changes_by_package():
    files = [("src/ai_governance/store.py", 3, 1), ("knowledge/rules/x.yaml", 5, 0), ("docs/a.md", 1, 0)]
    md = rn.render("9.9.9", "v9.9.8", "v9.9.9", files, [("099-x", "Eksempel")], "aaa", "bbb", 0, ["abc Eksempel"],
                   summary="Kort sammenfatning.")
    assert "## Sammenfatning" in md and "Kort sammenfatning." in md
    assert "| P1 Revisionsspor og lagring (kritisk) | 1 | +3 / −1 |" in md
    assert "| P2 HTTP-laget og sikkerhed (kritisk) | ingen ændring |  |" in md
    assert "Regelversion `aaa` → `bbb`" in md and "0 af 3.012" in md
    assert "### Vidensbasen" in md and "`knowledge/rules/x.yaml` (+5/−0)" in md


def test_changelog_section():
    text = "# Log\n\n## 1.2.0 – 2026-01-02\nNyt.\n\n- a\n\n## 1.1.0 – 2026-01-01\nGammelt.\n"
    assert rn.changelog_section(text, "1.2.0") == "Nyt.\n\n- a"
    assert rn.changelog_section(text, "1.1.0") == "Gammelt."
    assert rn.changelog_section(text, "3.0.0") == ""
