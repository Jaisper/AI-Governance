# Plan – 026 Ændringskontrol

| Krav | Hvor |
|---|---|
| FR-1 | `docs/teknisk/12-styring-af-kodeaendringer.md`; README (kapiteltabel og læsevejledning) |
| FR-2 | Kap. 02 §9, 05 §1-2 og §5.3, 06 §5, 07 §1-3, 10 (S7, Q4) |
| FR-3 | `scripts/smoke_ui.cjs`; `.github/workflows/ci.yml` (`ui-smoke`); `.gitignore` (`node_modules/`) |
| FR-4 | `.github/workflows/ci.yml` (`dependency-audit`, `permissions`), `.github/workflows/codeql.yml`, `.github/dependabot.yml` |
| FR-5 | `web/static/app.js` (`route`/`show`, `routeGen`/`routeDone`) |
| FR-6 | `pyproject.toml`, `src/ai_governance/__init__.py` (0.26.0) |
| FR-7 | `CHANGELOG.md`; CLAUDE.md (release-trin) |
| FR-8 | `scripts/release_notes.py`, `.github/workflows/release.yml`; kap. 07 §2-3, 09 §3, 10 (Q6), 11 §3, 12 |
| Tests | `tests/test_tech_docs.py` (12 kapitler). Røgtesten er verificeret mod den gamle router (fejler) og den nye (består). `tests/test_release.py` (FR-6–FR-8) |

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Uændret (golden master 0 af 3012) |
| II. Sporbarhed | Uændret |
| III. Konservativ | Uændret |
| IV. Regulering som data | Uændret; ingen ændring i vidensbasen |
| V. Dataminimering | Røgtesten bruger kun referencescenarierne; intet sendes ud |
| VI. Revisionsspor | Uændret |
| VII. Sikker integration | Styrket: afhængighedsscanning, CodeQL, mindste rettigheder i CI |
| VIII. Testdisciplin | Styrket: browser-røgtest i CI; regressionsdækning af routerfejlen |
