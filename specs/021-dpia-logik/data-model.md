# Datamodel – 021 Skærpet DPIA-logik

## Fakta (`classification.py`)

| Faktum | Trin | Betydning |
|---|---|---|
| `gdpr.inherent_profiling` | `_profiling` | Anvendelsen er i sig selv profilering efter GDPR art. 4(4) (`gdpr_profiling.inherent`). Sættes kun, når det er sandt (F4) |
| `gdpr.art9_data` | `_special_categories_and_minors` | Følsomme oplysninger efter art. 9(1). Sand, når `special_data_types` indeholder en art. 9-type eller ikke er oplyst (F3) |
| `gdpr.criminal_data` | `_special_categories_and_minors` | Oplysninger om strafbare forhold (art. 10) er valgt i `special_data_types` (F3) |
| `gdpr.art10_basis` | `_special_categories_and_minors` | Svaret på `art10_basis`, når strafbare forhold behandles (F3) |
| `gdpr.dpia_assumed_basis` | `_dpia` | Hårde DPIA-grundlag (lag 1-2), der kun er opfyldt på grund af ubesvarede spørgsmål (F1) |
| `gdpr.dpia_status` | `_dpia` | Ny værdi `required_pending_answers`: alle hårde grundlag hviler på antagelser (F1) |
| `ai_act.profiling_effective` | `_profiling` | Ændret: omfatter nu også `gdpr.inherent_profiling` og ubesvaret profilering ved `gdpr_profiling.presumed` (F4) |

## Funktioner

| Funktion | Betydning |
|---|---|
| `classification.effective_answers` | Svarene efter konsistenstjekkenes antagelser (F5) |
| `dpia.answers_for` | Relevante svar efter konsistenstjek – grundlag for screening, risikoforslag og artefakter (F5) |

## Godkendelsesgrundlag og API

| Felt | Betydning |
|---|---|
| `Dpia.approved_values["catalogue"]` | De katalogrisici, registreringen foreslog ved godkendelsen (F7) |
| `GET /api/systems/{id}/dpia` → `missing_risks` | Katalogrisici, der foreslås nu, men ikke er i DPIA'en (F7) |

## Regler (`knowledge/rules/classification.yaml`)

| Nøgle | Betydning |
|---|---|
| `gdpr_profiling.inherent.use_cases` | Anvendelser, der altid er profilering; svaret "nej" tilsidesættes |
| `gdpr_profiling.presumed.use_cases` | Anvendelser, hvor profilering antages, når svaret mangler |
| `dpia.yaml: decisive_answers` | Udvidet med seks svar (F6) |
| `dpia.yaml: not_decisive` | Svar, screeningen bruger uden at være afgørende, med begrundelse (F6) |
| `dpia.yaml: assumptions` | Gunstigste svar og afledte fakta pr. ubesvaret spørgsmål, til at afgøre antagne grundlag (F1) |

## Spørgsmål og krav

| Id | Betydning |
|---|---|
| Spørgsmålet `art10_basis` | Hjemmel for strafbare forhold (databeskyttelsesloven § 8, stk. 3, eller særlov) (F3) |
| Spørgsmålet `art9_basis` | Ændret `when`: kun når der kan være art. 9-oplysninger (F3) |
| Kravet `GDPR-ART10` | Art. 10; databeskyttelsesloven § 8, stk. 3-5 (F3) |

## Issues

| Id | Art | Betydning |
|---|---|---|
| `dpia_required_assumed` | `missing_answer` | Et hårdt DPIA-grundlag hviler på ubesvarede spørgsmål (F1) |
| `art10_basis` | `legal_review` | Hjemlen for strafbare forhold er ikke vurderet (F3) |
| `dpia_decision_unknown_answers` | `legal_review` | En "ingen høj risiko"-beslutning er truffet med ukendte afgørende svar og lægges ikke til grund (F8) |
