"""Versioner i CHANGELOG.md, der mangler et tag – og hvilken commit tagget skal sidde på (specs/029).

En version tagges på den commit, der første gang satte versionen i `pyproject.toml` (versionsbumpet). En version, der
aldrig har stået i `pyproject.toml` (0.25.0 blev indført bagud i specs/026), tagges på commitet lige før den næste
versions bump. Release notes for en version laves ud fra forskellen til den forrige versions commit.

Skriver én linje pr. manglende version, ældste først: `<version> <commit> <forrige commit eller tag>`. Bruges af
`.github/workflows/release.yml`, som opretter tag og GitHub-release for hver linje.

Brug:
    python scripts/release_tags.py

Kræver hele git-historikken og tags (i GitHub Actions: actions/checkout med fetch-depth: 0).
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def changelog_versions(text: str) -> list[str]:
    """Versionerne i CHANGELOG.md, nyeste først."""
    return re.findall(r"^## (\d+\.\d+\.\d+) ", text, re.M)


def bump_commit(repo: Path, version: str) -> str | None:
    """Den første commit, hvor `pyproject.toml` angiver `version`."""
    out = git(repo, "log", "--reverse", "--format=%H", f'-Sversion = "{version}"', "HEAD", "--", "pyproject.toml")
    return out.splitlines()[0] if out else None


def plan(repo: Path) -> list[tuple[str, str, str]]:
    """(version, commit, forrige) for versioner uden tag, ældste først."""
    versions = changelog_versions((repo / "CHANGELOG.md").read_text(encoding="utf-8"))
    commits: dict[str, str] = {}
    newer: str | None = None
    for v in versions:  # nyeste først, så en version uden bump kan ankres til den næste versions bump
        c = bump_commit(repo, v)
        if c is None:
            if newer is None:
                raise SystemExit(f"Version {v} står ikke i pyproject.toml, og der er ingen nyere version at ankre til")
            c = git(repo, "rev-parse", f"{commits[newer]}^")
        commits[v] = c
        newer = v
    tags = set(git(repo, "tag", "-l", "v*").splitlines())
    root = git(repo, "rev-list", "--max-parents=0", "HEAD").splitlines()[0]
    out = []
    oldest_first = list(reversed(versions))
    for i, v in enumerate(oldest_first):
        if f"v{v}" in tags:
            continue
        prev = commits[oldest_first[i - 1]] if i else root
        out.append((v, commits[v], prev))
    return out


def main() -> int:
    for v, c, prev in plan(ROOT):
        print(v, c, prev)
    return 0


if __name__ == "__main__":
    sys.exit(main())
