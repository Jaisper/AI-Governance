# Plan – 028 Logning

| Krav | Hvor |
|---|---|
| FR-1, FR-2, FR-4 | `src/ai_governance/oplog.py` (ny); middleware i `web/app.py` (`route_template`, `problem_reason`); `cli.py serve` (`access_log=False`) |
| FR-3 | `web/app.py` (`X-Request-ID`) |
| FR-5 | `web/api.py` (`call_route` → `GovernanceApi.log_export`); `cli.py` (`_log_export`) |
| Tests | `tests/test_logging.py`; `tests/test_archive.py` (udtræk er nu sidste hændelse) |
| Docs | Kap. 02 §2, §6 og §6a, 06, 08 §8, 10 (S10), 11 (P2), guide 08; CHANGELOG 0.28.0; CLAUDE.md; `scripts/release_notes.py` (P2) |

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Uændret (golden master 0 af 3.012) |
| II. Sporbarhed | Udtræk er nu sporbare i revisionssporet |
| III. Konservativ | Uændret |
| IV. Regulering som data | Uændret |
| V. Dataminimering | Driftsloggen har ingen personoplysninger (testet). Udtræk logger kun rute, fil og format |
| VI. Revisionsspor | Udvidet med `data.exported` i samme hash-kæde |
| VII. Sikker integration | Fejlbeskeder, der kan indeholde svar fra målsystemer, logges ikke |
| VIII. Testdisciplin | `test_logging.py` |
