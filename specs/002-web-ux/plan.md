# Implementation Plan: Webbrugerflade

**Branch**: `002-web-ux` | **Spec**: [spec.md](spec.md)

## Technical Context
- **Backend**: FastAPI + uvicorn (valgfri extra `web`), tyndt lag over `GovernanceService`
- **Frontend**: én side, vanilla JS (ES modules) + CSS, ingen build, ingen CDN
- **Routing**: hash-routes `#/`, `#/system/{id}/{registrering|vurdering|integration|dossier}`, `#/krav`
- **Assistent**: `AgentSession` (refaktoreret fra `intake/agent.py`) holdes i hukommelsen pr. system
- **Testing**: pytest + FastAPI TestClient; Playwright-screenshots til visuel kontrol

## Constitution Check
| Princip | Opfyldelse |
|---|---|
| I Deterministisk | UI viser klassifikation fra service; ingen logik i JS |
| II Sporbarhed | Hjemmel vises ved hver konklusion og hvert krav |
| III Konservativ | Åbne punkter vises fremtrædende; "Ved ikke" er altid et synligt valg hvor tilladt |
| IV Regulering som data | `informs`/`description` tilføjes i YAML, ikke i JS |
| V Dataminimering | Integrationsvisningen viser præcis payload fra `mapping.py` |
| VI Revisionsspor | Alle ændringer via service; aktør fra SSO-header |
| VII Sikker integration | Bekræftelsesdialog før sync |
| VIII Tests | API-tests for alle endpoints |

## Structure
```text
src/ai_governance/web/
  app.py            FastAPI-app + JSON-API
  static/index.html
  static/app.css
  static/app.js
specs/002-web-ux/contracts/api.md
tests/test_web.py
```
