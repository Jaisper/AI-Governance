"""Release notes for en version: hvad er ændret, og hvor i koden (specs/026).

Sammenligner to git-referencer og skriver Markdown med:
  - specs i releasen (nye eller ændrede mapper under specs/)
  - berørte områder grupperet efter gennemgangspakkerne P1–P10 (docs/teknisk/11-kodegennemgang.md), så en reviewer
    straks kan se, om de kritiske dele er ændret
  - regelversion før og efter, og hvor mange vurderinger golden master ændrer
  - sammenfatningen for versionen fra CHANGELOG.md og commits i releasen

Brug:
    python scripts/release_notes.py --from v0.25.0 --to HEAD --version 0.26.0 > release-notes.md

Kræver hele git-historikken (i GitHub Actions: actions/checkout med fetch-depth: 0).
"""
from __future__ import annotations

import argparse
import fnmatch
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Gennemgangspakker (kap. 11 §3) og øvrige områder. Den første matchende gruppe vinder.
AREAS: list[tuple[str, str, list[str]]] = [
    ("P1", "Revisionsspor og lagring (kritisk)", ["src/ai_governance/store.py"]),
    ("P2", "HTTP-laget og sikkerhed (kritisk)", ["src/ai_governance/web/app.py", "src/ai_governance/web/api.py",
                                                  "src/ai_governance/config.py", "src/ai_governance/oplog.py"]),
    ("P3", "Klassifikationen (høj)", ["src/ai_governance/classification.py", "src/ai_governance/conditions.py",
                                      "src/ai_governance/knowledge.py", "src/ai_governance/intake/engine.py",
                                      "knowledge/rules/classification.yaml"]),
    ("P4", "Applikationslaget og livscyklus (høj)", ["src/ai_governance/service.py", "src/ai_governance/lifecycle.py",
                                                      "src/ai_governance/obligations.py", "src/ai_governance/implementation.py"]),
    ("P5", "Claude i løsningen (høj)", ["src/ai_governance/intake/agent.py", "src/ai_governance/intake/tools.py",
                                        "src/ai_governance/guide.py"]),
    ("P6", "Integration (høj)", ["src/ai_governance/mapping.py", "src/ai_governance/sync.py",
                                 "src/ai_governance/connectors/*", "knowledge/mappings/data_ownership.yaml"]),
    ("P7", "Dokumenter (middel)", ["src/ai_governance/dpia.py", "src/ai_governance/artefacts.py",
                                   "src/ai_governance/incidents.py", "src/ai_governance/fasttrack.py"]),
    ("P8", "Visning og rapport (middel)", ["src/ai_governance/views.py", "src/ai_governance/report.py",
                                           "src/ai_governance/models.py"]),
    ("P9", "Webfladen (middel)", ["src/ai_governance/web/static/*", "src/ai_governance/web/assets.py"]),
    ("P10", "CLI, demo og scripts (lav)", ["src/ai_governance/cli.py", "src/ai_governance/intake/cli_intake.py",
                                           "src/ai_governance/web/demo.py", "src/ai_governance/__init__.py",
                                           "src/ai_governance/*/__init__.py", "scripts/*"]),
    ("VB", "Vidensbasen (regler og krav – kræver Compliance)", ["knowledge/*"]),
    ("CI", "GitHub, CI, konfiguration og afhængigheder", [".github/*", "pyproject.toml", ".gitignore", "config/*"]),
    ("T", "Tests", ["tests/*"]),
    ("D", "Dokumentation og specs", ["docs/*", "specs/*", "README.md", "CLAUDE.md", "CHANGELOG.md", ".specify/*"]),
]
OTHER = ("X", "Øvrige filer")


def area(path: str) -> tuple[str, str]:
    """Pakken eller området for en fil."""
    for key, title, patterns in AREAS:
        if any(fnmatch.fnmatch(path, p) for p in patterns):
            return key, title
    return OTHER


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def changed_files(frm: str, to: str) -> list[tuple[str, int, int]]:
    """(fil, tilføjede linjer, slettede linjer) mellem to referencer."""
    out = []
    for line in git("diff", "--numstat", f"{frm}..{to}").splitlines():
        add, dele, path = line.split("\t", 2)
        out.append((path, int(add) if add != "-" else 0, int(dele) if dele != "-" else 0))
    return out


def _extract(ref: str, path: str, dest: Path) -> bool:
    try:
        data = subprocess.run(["git", "archive", ref, path], cwd=ROOT, check=True, capture_output=True).stdout
    except subprocess.CalledProcessError:
        return False
    tarfile.open(fileobj=io.BytesIO(data)).extractall(dest, filter="data")
    return True


def rule_version_at(ref: str) -> str:
    """Regelversionen, som den var i `ref` (hash af vidensbasens normative indhold)."""
    sys.path.insert(0, str(ROOT / "src"))
    from ai_governance import knowledge
    with tempfile.TemporaryDirectory() as tmp:
        if not _extract(ref, "knowledge", Path(tmp)):
            return "–"
        return knowledge.rule_version_of(Path(tmp) / "knowledge")


def golden_changes(frm: str, to: str) -> int | None:
    """Antal svarkombinationer, hvis klassifikation er ændret i golden master mellem de to referencer."""
    def load(ref):
        try:
            return json.loads(git("show", f"{ref}:tests/golden/classification.json"))
        except subprocess.CalledProcessError:
            return None
    a, b = load(frm), load(to)
    if a is None or b is None:
        return None
    ca, cb = a.get("cases", a), b.get("cases", b)
    if isinstance(ca, dict):
        return sum(1 for k in set(ca) | set(cb) if ca.get(k) != cb.get(k))
    return sum(1 for x, y in zip(ca, cb, strict=False) if x != y) + abs(len(ca) - len(cb))


def spec_titles(files: list[str], ref: str) -> list[tuple[str, str]]:
    """Specs, der er nye eller ændrede i releasen, med titlen fra spec.md."""
    out = []
    for d in sorted({f.split("/")[1] for f in files if f.startswith("specs/") and f.count("/") >= 2}):
        try:
            first = git("show", f"{ref}:specs/{d}/spec.md").splitlines()[0]
            out.append((d, re.sub(r"^#\s*(\d+\s*[–-]\s*)?", "", first)))
        except (subprocess.CalledProcessError, IndexError):
            out.append((d, d))
    return out


def changelog_section(text: str, version: str) -> str:
    """Afsnittet for `version` i CHANGELOG.md (overskriften `## <version> …`) uden overskriften."""
    m = re.search(rf"^## {re.escape(version)}\b.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def render(version: str, frm: str, to: str, files: list[tuple[str, int, int]], specs: list[tuple[str, str]],
           rule_before: str, rule_after: str, golden: int | None, commits: list[str], summary: str = "") -> str:
    """Markdown-sedlen. Ren funktion, så den kan testes uden git-historik."""
    lines = [f"# AI Governance {version}", "", f"Ændringer fra `{frm}` til `{to}`.", ""]
    if summary:
        lines += ["## Sammenfatning", "", summary, ""]
    lines += ["## Specs i releasen", ""]
    lines += [f"- [`{d}`](specs/{d}/spec.md) – {t}" for d, t in specs] or ["- Ingen"]
    lines += ["", "## Regler og vurderinger", ""]
    if rule_before == rule_after:
        lines.append(f"- Regelversion uændret: `{rule_after}`")
    else:
        lines.append(f"- Regelversion `{rule_before}` → `{rule_after}` (se `knowledge/CHANGELOG.md`). "
                     "Gemte vurderinger markeres som forældede og genberegnes med `aigov reassess`")
    if golden is None:
        lines.append("- Golden master: ikke sammenlignet")
    elif golden == 0:
        lines.append("- Golden master: ingen vurderinger ændret (0 af 3.012)")
    else:
        lines.append(f"- Golden master: **{golden} vurderinger ændret** – begrundelsen står i specs")
    groups: dict[tuple[str, str], list[tuple[str, int, int]]] = {}
    for f in files:
        groups.setdefault(area(f[0]), []).append(f)
    order = [(k, t) for k, t, _ in AREAS] + [OTHER]
    lines += ["", "## Berørte områder", "",
              "Pakkerne P1–P10 er gennemgangspakkerne i `docs/teknisk/11-kodegennemgang.md`, ordnet efter risiko.", "",
              "| Område | Filer | Linjer +/− |", "|---|---|---|"]
    for key, title in order:
        g = groups.get((key, title), [])
        if key.startswith("P") or g:
            text = f"{len(g)}" if g else "ingen ændring"
            lines.append(f"| {key + ' ' if key.startswith('P') else ''}{title} | {text} | "
                         f"{'+' + str(sum(a for _, a, _ in g)) + ' / −' + str(sum(d for _, _, d in g)) if g else ''} |")
    for key, title in order:
        g = groups.get((key, title), [])
        if g and (key.startswith("P") or key == "VB"):
            head = f"{key} {title}" if key.startswith("P") else title
            lines += ["", f"### {head}", ""] + [f"- `{p}` (+{a}/−{d})" for p, a, d in g]
    lines += ["", "## Commits", ""] + [f"- {c}" for c in commits]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from", dest="frm", required=True, help="Forrige release (tag eller commit)")
    ap.add_argument("--to", default="HEAD")
    ap.add_argument("--version", required=True)
    a = ap.parse_args()
    files = changed_files(a.frm, a.to)
    commits = git("log", "--format=%h %s", f"{a.frm}..{a.to}").splitlines()
    summary = changelog_section(git("show", f"{a.to}:CHANGELOG.md"), a.version) if "CHANGELOG.md" in git(
        "ls-tree", "--name-only", a.to) else ""
    sys.stdout.write(render(a.version, a.frm, a.to, files, spec_titles([f for f, _, _ in files], a.to),
                            rule_version_at(a.frm), rule_version_at(a.to), golden_changes(a.frm, a.to), commits,
                            summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
