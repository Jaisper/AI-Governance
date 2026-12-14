# Plan – 018 Sikkerhedsrettelser

## Tilgang
| Krav | Hvor |
|---|---|
| FR-1 | `web/api.py`: `self.sessions` nøgles på `(system_id, actor)` med tidsstempel; oprydning ved hvert kald |
| FR-2 | `intake/tools.py` (værktøjet fjernes, kilde `agent`), `intake/agent.py` (prompt, CLI-bekræftelse), `models.py` (`AnswerSource`), `service.py` (`agent` er bekræftet), `app.js` (kildeetiket) |
| FR-3, FR-4, FR-5, FR-6 | `web/app.py`: én middleware for headere, CSRF og SSO-krav; `docs_url` styres af miljøvariabel; `app.js` sender headeren |
| FR-7 | `store.py` (`head()`, `verify_audit_chain(anchor)`), `cli.py`, `web/api.py` |

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Uændret. Assistenten mister en evne, får ingen |
| II. Sporbarhed | Kilden `agent` gør revisionssporet mere præcist |
| III. Konservativ | Ubekræftede svar forbliver ubekræftede, indtil et menneske handler |
| IV. Regulering som data | Uændret; vidensbasen røres ikke |
| V. Dataminimering | Uændret |
| VI. Revisionsspor | Forankring mod omskrivning (FR-7); korrekt aktør på værktøjskald (FR-1) |
| VII. Sikker integration | CSRF, headere, lukket OpenAPI, krav om SSO-bruger |
| VIII. Testdisciplin | `tests/test_security.py` dækker FR-1 – FR-7 |

## Risiko
CSRF-headeren kræver, at alle klienter af API'et sender den. Webfladen gør det. Andre klienter (scripts)
skal tilføje den – det beskrives i drift-kapitlet.
