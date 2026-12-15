# Plan – 021 Skærpet DPIA-logik

## F8
| Krav | Hvor |
|---|---|
| FR-1, FR-2 | `service._record_decision`: afvis `no_high_risk`, når `gdpr.dpia_basis["unknown"]` ikke er tom |
| FR-3 | `classification._dpia`: en `no_high_risk`-beslutning gælder kun uden ukendte afgørende svar; ellers flag `dpia_decision_unknown_answers` |
| FR-4 | `web/static/js/views/assessment.js` (`decide`): radioknap deaktiveret + forklaring |
| FR-5 | `docs/guide/05-dpia.md` |
| Tests | `tests/test_gdpr_completeness.py` |

Spørgsmålenes tekst hentes fra spørgeskemaet (`knowledge.questionnaire().by_id()`), så fejlbesked og flag er
forståelige uden id'er. Hjælpefunktionen `dpia.unknown_labels` bruges både af service og klassifikation.

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Ja; samme input giver samme resultat. Golden master opdateres bevidst |
| II. Sporbarhed | Flaget har reference (GDPR art. 35(1)) |
| III. Konservativ | Styrket: ukendt kan ikke længere føre til fravalg af DPIA |
| IV. Regulering som data | Listen over afgørende svar ligger fortsat i `dpia.yaml`; ingen nye regler i Python |
| V. Dataminimering | Uændret |
| VI. Revisionsspor | Uændret; afviste beslutninger gemmes ikke |
| VII. Sikker integration | Uændret |
| VIII. Testdisciplin | Nye tests for afvisning, tilladt "DPIA påkrævet" og gamle beslutninger |
