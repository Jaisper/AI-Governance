# CLAUDE.md

## Arbejdsgang (spec-driven)
1. Læs `.specify/memory/constitution.md` – den går forud for alt andet.
2. Ny feature: opret `specs/NNN-kort-navn/` med `spec.md` → `plan.md` (inkl. Constitution Check) → `tasks.md`,
   før der skrives kode. Brug `/speckit.*`-kommandoerne hvis Spec Kit er installeret (`specify init --here --ai claude`).
3. Implementér task for task, og markér `[X]` i `tasks.md`.

## Regler
- Regulatoriske regler og krav ligger i `knowledge/*.yaml` – ikke i Python. Nye fakta i `classification.py`
  skal dokumenteres i `specs/.../data-model.md`.
- Hver klassifikationskonklusion skal have `reference` (testes).
- Kun felter i `knowledge/mappings/data_ownership.yaml` må sendes til målsystemer.
- Brugertekst på dansk, kode på engelsk. Spørgsmål skrives til forretningsfolk: hverdagssprog, ingen lovhenvisninger
  eller fagudtryk i `text` – lovgrundlag i `reference`/`why`, forklaringer i `help` (specs/022, testes).
- Kør `ruff check .` og `pytest` før commit. `tests/test_golden_master.py` fejler, hvis klassifikationen ændres:
  er ændringen bevidst, kør `python scripts/golden_master.py --update` og forklar antallet af ændrede tilfælde (specs/019).
- Release (specs/026): hæv versionen i `pyproject.toml` og `src/ai_governance/__init__.py`, tilføj en sektion øverst i
  `CHANGELOG.md` (testes). Ved merge til `main` opretter `release.yml` selv tag `vX.Y.Z` og release notes (specs/029) –
  tag ikke manuelt. Nye kildefiler skal høre til en gennemgangspakke i `scripts/release_notes.py` (testes). Hellere flere små commits pr. spec end én stor.

## Struktur
- `src/ai_governance/` – `classification.py` (regler), `obligations.py`, `store.py` (audit), `service.py`,
  `mapping.py`, `sync.py`, `views.py`, `web/` (`api.py` = al endpoint-logik og rutetabellen `_ROUTES`, som FastAPI `app.py` og browser-demoen `demo.py` bygges fra; frontend i `static/`: vanilla JS i ES-moduler, ingen build – `app.js` + `js/core.js`, `js/labels.js`, `js/views/*.js`), `connectors/`, `intake/` (engine, CLI-intake, Claude-agent + værktøjer), `cli.py`
- `knowledge/rules/classification.yaml` – fortolkningsregler til klassifikationen (indbygget profilering, krydstjek mod art. 5, spørgsmål der skal besvares før risikoklassen fastlægges; specs/009)
- `lifecycle.py` – godkendelsers grundlag (needs_review), forældede vurderinger og genberegning (`reassess`) (specs/012)
- `knowledge/rules/incidents.yaml` – rollebestemte hændelsesregler (art. 73 / art. 26(5) / DORA); motor i `incidents.py` (specs/011)
- `store.py` skriver i `BEGIN IMMEDIATE`-transaktioner (`_tx()`) med versionskontrol (`ConflictError`) – brug
  `_tx()` til nye skrivninger (specs/014)
- Krav i `knowledge/regulations/*.yaml` har kildetype, verifikation (eksplicit pr. krav, aldrig i `defaults`,
  specs/014) og anvendelsesdato (specs/011). Kør
  `python scripts/build_traceability.py` efter ændringer – `docs/traceability.md` testes for at være ajour
- Regelversionen hasher kun normativt indhold (`EDITORIAL_KEYS` i `knowledge.py`). Ændres den, tilføj en linje i
  `knowledge/CHANGELOG.md` (testes, specs/013)
- `knowledge/intake/fasttrack.yaml` – fasttrack-profiler (fx Copilot Studio-agenter): stopspørgsmål og faste svar; motor i `fasttrack.py`, samme klassifikation som alle andre (specs/010)
- `knowledge/artefacts/` – udløste dokumenttyper (YAML; motor i `artefacts.py`, se README i mappen)
- `docs/guide/` – brugervejledningen (markdown; vises i appen via `guide.py`, se specs/008) – opdatér den, når flowet ændres
- `examples/` – referencescenarier, som tests bygger på
- `scripts/build_pages.py` – bygger GitHub Pages-demoen (nye API-ruter tilføjes kun i `_ROUTES` i `web/api.py` – testes)
- `classification.py` er delt i navngivne trin, der deler `_State`; nye mellemresultater erklæres i `_State` (specs/019)
- `oplog.py` – driftslog (JSON til stderr/SIEM) uden personoplysninger: ingen bruger, sti, query, indhold eller
  fejlbeskeder. Ændringer og udtræk af data hører i revisionssporet, ikke i driftsloggen (specs/028)
- `docs/teknisk/11-kodegennemgang.md` – gennemgangspakker, invarianter og godkendelseslog til den formelle kodegennemgang
