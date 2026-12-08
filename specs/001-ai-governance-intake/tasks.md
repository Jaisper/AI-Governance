# Tasks: AI Governance – intake, klassifikation og integration

**Input**: spec.md, plan.md, data-model.md, contracts/
Format: `[ID] [P?] [Story] Beskrivelse` – [P] = kan køres parallelt.

## Phase 1: Setup
- [X] T001 Projektstruktur, `pyproject.toml`, `.gitignore`
- [X] T002 [P] `config/settings.example.yaml` med connector-opsætning (ingen hemmeligheder)
- [X] T003 [P] `CLAUDE.md` med arbejdsgang (spec-driven, constitution)

## Phase 2: Foundational (blokerer alle stories)
- [X] T004 Datamodeller i `src/ai_governance/models.py`
- [X] T005 [P] Betingelsesmotor i `src/ai_governance/conditions.py`
- [X] T006 [P] Vidensbase-loader med dublet-tjek i `src/ai_governance/knowledge.py`
- [X] T007 Vidensbase: `knowledge/regulations/*.yaml`, `knowledge/intake/questionnaire.yaml`, `knowledge/mappings/data_ownership.yaml`
- [X] T008 Governance-store med hash-kædet revisionsspor i `src/ai_governance/store.py`

## Phase 3: US1 – Intake (P1) 🎯 MVP
- [X] T009 [US1] Spørgeskemamotor (relevans, validering, normalisering) i `intake/engine.py`
- [X] T010 [US1] Service-lag (record/confirm/recompute) i `service.py`
- [X] T011 [US1] Regelbaseret CLI-intake med prefill i `intake/cli_intake.py`
- [X] T012 [US1] YAML-import + eksempler i `examples/`
- [X] T013 [P] [US1] Tests: betingede spørgsmål, validering, vilkårlig svarrækkefølge

## Phase 4: US2 – Klassifikation og krav (P1)
- [X] T014 [US2] Klassifikation i `classification.py`
- [X] T015 [US2] Kravafledning med statusbevarelse i `obligations.py`
- [X] T016 [P] [US2] Tests: referencescenarier (kredit, chatbot, forbudt, art. 6(3), ved-ikke-CIF, regelbaseret)

## Phase 5: US3 – Integration (P2)
- [X] T017 [US3] Payload-bygger fra datamapping i `mapping.py`
- [X] T018 [P] [US3] ServiceNow Table API-connector i `connectors/servicenow.py`
- [X] T019 [P] [US3] Decision Focus-connector (fil + generisk REST) i `connectors/decision_focus.py`
- [X] T020 [P] [US3] ARIS-connector (fil + konfigurerbar REST) i `connectors/aris.py`
- [X] T021 [US3] Sync-orkestrering (dry-run, hash-idempotens, audit) i `sync.py`
- [X] T022 [P] [US3] Tests: dataminimering (SC-003), idempotens (SC-005), fil-eksport

## Phase 6: US1 – Claude-agent (P1, kræver US1+US2)
- [X] T023 [US1] Agent-værktøjer jf. `contracts/agent-tools.md` i `intake/tools.py`
- [X] T024 [US1] Agent-loop (manuel, audit-logget) i `intake/agent.py`
- [X] T025 [P] [US1] Tests af værktøjer uden API-kald

## Phase 7: US4/US5 – Dossier, revisionsspor, status
- [X] T026 [US4] Markdown-dossier i `report.py`
- [X] T027 [US4] Tests: manipulation af revisionsspor opdages (SC-004)
- [X] T028 [US5] Statusopdatering via CLI

## Phase 8: Polish
- [X] T029 CLI `aigov` jf. `contracts/cli.md`
- [X] T030 [P] README, `docs/arkitektur.md`, `docs/integrationer.md`, `docs/vedligehold.md`
- [X] T031 [P] CI-workflow (pytest) i `.github/workflows/ci.yml`
- [X] T032 Vidensbase-tests: alle `applies_when` refererer til kendte fakta; alle `when` til kendte spørgsmål

## Dependencies
Setup → Foundational → US1/US2 (parallelt) → US3 → Agent → US4/US5 → Polish
