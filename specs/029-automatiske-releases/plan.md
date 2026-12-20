# Plan – 029 Automatiske releases

| Krav | Hvor |
|---|---|
| FR-1, FR-5 | `.github/workflows/release.yml` udløses ved push til `main` og manuelt; tests før tag; `gh release create --target` opretter tag og release |
| FR-2, FR-3 | `scripts/release_tags.py` (ny): versioner i `CHANGELOG.md` uden tag og deres commit (`git log -S` på `pyproject.toml`) |
| FR-4 | `scripts/release_notes.py` (uændret), kaldt med forrige versions commit |
| Tests | `tests/test_release.py` – midlertidigt git-repo med versioner med og uden bump og tag |
| Docs | Kap. 07 (`release.yml`), 06, 04, 12 (testantal); CHANGELOG 0.28.1; CLAUDE.md; README |

Tags oprettes af GitHub Actions med `GITHUB_TOKEN` (`contents: write`). Tags oprettet sådan udløser ikke andre
workflows, så release oprettes i samme job.

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Uændret (golden master 0 af 3.012) |
| II. Sporbarhed | Forbedret: hver version kan slås op på sit tag |
| III. Konservativ | Uændret |
| IV. Regulering som data | Uændret |
| V. Dataminimering | Uændret – release notes indeholder kun kode- og specændringer |
| VI. Revisionsspor | Uændret |
| VII. Sikker integration | Workflowet har kun `contents: write`; ingen nye hemmeligheder |
| VIII. Testdisciplin | Ny test af `release_tags.py`; tests kører før tag |
