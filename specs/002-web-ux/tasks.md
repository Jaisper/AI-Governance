# Tasks: Webbrugerflade

## Phase 1: Fundament
- [X] T101 Vidensbase: `description`/`informs` på trin og `informs` på spørgsmål; model opdateret
- [X] T102 Service: ryd svar (null) med revisionsspor; tilstandsfunktion (fuldstændighed, næste trin, sync-status)
- [X] T103 Refaktorér agent til `AgentSession` (genbruges af CLI og web)

## Phase 2: API
- [X] T104 FastAPI-app jf. `contracts/api.md` i `web/app.py`
- [X] T105 [P] `aigov serve`-kommando og `web`-extra i `pyproject.toml`
- [X] T106 [P] API-tests i `tests/test_web.py`

## Phase 3: Brugerflade
- [X] T107 [US1] Porteføljeoverblik med nøgletal, filtre og integrationsstatus
- [X] T108 [US2] Registrering: trinliste, spørgsmålskort med chips, autosave, ServiceNow-opslag, bekræft, live-panel
- [X] T109 [US2] Assistent-skuffe (chat)
- [X] T110 [US3] Vurdering pr. område med krav og status
- [X] T111 [US4] Integration: fire kolonner, status, bekræftelsesdialog
- [X] T112 [US5] Dossier og revisionsspor
- [X] T113 [US6] Kravbibliotek

## Phase 4: Polish
- [X] T114 Visuel kontrol med Playwright-screenshots
- [X] T115 README/docs opdateret
