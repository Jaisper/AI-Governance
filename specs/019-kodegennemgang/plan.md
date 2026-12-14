# Plan – 019 Klar til formel kodegennemgang

## Tilgang
| Krav | Hvor |
|---|---|
| FR-1 | `scripts/golden_master.py`, `tests/golden/classification.json`, `tests/test_golden_master.py` |
| FR-2 | `classification.py`: en `_State`-klasse (fakta, begrundelser, åbne punkter, svar, beslutninger og erklærede mellemresultater) og en funktion pr. trin; `classify()` kalder trinene i fast rækkefølge |
| FR-3 | `web/app.py`: ruter registreres i en løkke over `_ROUTES`; særtilfælde (downloads, brugeridentitet) beskrives i tabellen |
| FR-4 | `web/static/*.js`; `build_pages.py` og tests, der læser `app.js` |
| FR-5 | Alle moduler i `src/ai_governance/` |
| FR-6 | `pyproject.toml`, `.github/workflows/`, `.github/pull_request_template.md`, `docs/teknisk/11-kodegennemgang.md` |

Rækkefølge: FR-1 først (sikkerhedsnet), derefter én commit pr. krav, så hver kan gennemgås for sig.

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Uændret; bevises af golden master (FR-1) |
| II. Sporbarhed | Uændret; `reference` på hver konklusion testes fortsat |
| III. Konservativ | Uændret |
| IV. Regulering som data | Vidensbasen røres ikke; regelversionen er uændret |
| V. Dataminimering | Uændret |
| VI. Revisionsspor | Uændret; invarianter i `store.py` kommenteres |
| VII. Sikker integration | Middleware fra specs/018 bevares; testes |
| VIII. Testdisciplin | Golden master + rutetest + eksisterende tests |

## Risiko
Golden master fanger kun de kombinationer, generatoren laver. Generatoren dækker 95 % af grenene i
`classification.py` (målt med `coverage --branch`); de eksisterende scenariotests dækker resten.
