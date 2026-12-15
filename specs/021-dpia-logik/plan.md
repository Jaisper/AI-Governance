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

## F4
| Krav | Hvor |
|---|---|
| FR-6 | `knowledge/rules/classification.yaml`: `gdpr_profiling` (`inherent`, `presumed`, reference) |
| FR-7–FR-9 | `classification._profiling` |
| FR-10 | `consistency_checks.individual_use_without_persons` + `aml_monitoring` |
| Tests | `tests/test_audit_phase0.py` |
| Dok. | `docs/guide/05-dpia.md`, `data-model.md`, CHANGELOG, `docs/traceability.md` |

Det eksisterende faktum `ai_act.profiling_effective` bruges fortsat både for AI Act og GDPR (art. 4(4) afhænger
ikke af AI Act-scope). For et bilag III-system betyder det, at svindel- eller hvidvaskprofilering også udelukker
art. 6(3)-undtagelsen. Det er i tråd med art. 6(3), sidste afsnit.

## F3
| Krav | Hvor |
|---|---|
| FR-11, FR-12 | `classification._special_categories_and_minors`: `gdpr.art9_data`, `gdpr.criminal_data` (`ART9_TYPES`) |
| FR-13 | `dpia.yaml` (pkt. 7), `regulations/gdpr.yaml` (GDPR-ART22-4), `regulations/pension.yaml` (PEN-HEALTH-DATA), `dpia_risks.yaml`, `classification._pension_and_insurance`, `questionnaire.yaml` (`art9_basis.when`) |
| FR-14 | `questionnaire.yaml` (`art10_basis`), `classification._special_categories_and_minors` |
| FR-15 | `regulations/gdpr.yaml` (GDPR-ART10) |
| FR-16 | `artefacts/ropa.yaml` |
| Tests | `tests/test_gdpr_completeness.py` |

## F1
| Krav | Hvor |
|---|---|
| FR-17 | `knowledge/gdpr/dpia.yaml`: `assumptions` |
| FR-18 | `dpia.screen` (`_assumed`, `_benign`, `assumed_basis`, `assumed_answers`, `provisional`) |
| FR-19, FR-20 | `classification._dpia`; etiketter i `report.py` og `web/static/js/labels.js`; screeningsbanneret i `web/static/js/views/dpia.js` (antagne grundlag og spørgsmål i klar tekst) |
| Tests | `tests/test_gdpr_completeness.py` |

Screeningen køres op til én gang pr. relevant antagelse ekstra, men kun når et hårdt grundlag er opfyldt og der er
ubesvarede spørgsmål. Golden master (3012 tilfælde) kører stadig på få sekunder.

## F7
| Krav | Hvor |
|---|---|
| FR-21 | `dpia.catalogue_ids`; `lifecycle.basis_values` (nøglen `catalogue`) |
| FR-22 | `lifecycle.check_approval` (nye grundlagsnøgler bliver udgangspunkt) |
| FR-23 | `dpia.missing_catalogue_risks`; `web/api.get_dpia`; `web/static/js/views/dpia.js` og `app.js` (`dpia-risk-catalogue`) |
| FR-24 | `lifecycle.apply_approvals` |
| Tests | `tests/test_operations.py` |

## F5/F6
| Krav | Hvor |
|---|---|
| FR-25 | `classification._apply_consistency`, `classification.effective_answers` |
| FR-26 | `dpia.answers_for`, `dpia.screening_for`, `dpia.proposed_risks`, `artefacts.context` |
| FR-27, FR-28 | `knowledge/gdpr/dpia.yaml` (`decisive_answers`, `not_decisive`); afhængigheder i `web/static/js/labels.js` |
| FR-29 | `tests/test_gdpr_completeness.py` |

`dpia.answers_for` importerer `classification` og `intake.engine` lokalt, fordi `classification` importerer `dpia`.

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Ja; samme input giver samme resultat. Golden master opdateres bevidst |
| II. Sporbarhed | Flaget har reference (GDPR art. 35(1)) |
| III. Konservativ | Styrket: ukendt kan ikke længere føre til fravalg af DPIA |
| IV. Regulering som data | Listen over afgørende svar ligger fortsat i `dpia.yaml`; F4's anvendelseslister ligger i `classification.yaml`, ikke i Python |
| V. Dataminimering | Uændret |
| VI. Revisionsspor | Uændret; afviste beslutninger gemmes ikke |
| VII. Sikker integration | Uændret |
| VIII. Testdisciplin | Nye tests for afvisning, tilladt "DPIA påkrævet" og gamle beslutninger |
