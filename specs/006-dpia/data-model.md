# Data Model: DPIA (feature 006)

## Nye/ændrede fakta
| Fakta | Type | Afledning | Hjemmel |
|---|---|---|---|
| `gdpr.special_categories` | bool | personoplysninger og `special_categories` | GDPR art. 9 |
| `gdpr.dpia_criteria` | list[str] | opfyldte kriterier i `knowledge/gdpr/dpia.yaml` | EDPB WP248 rev.01 |
| `gdpr.dpia_mandatory_basis` | list[str] | opfyldte `mandatory`-tilfælde | GDPR art. 35(3); AI Act art. 26(9) |
| `gdpr.dpia_required` | bool | personoplysninger ∧ (mandatory ∨ kriterier ≥ tærskel) | GDPR art. 35(1) |

Betingelser evalueres mod fakta + `answers.<id>` (alle spørgsmål, `None` hvis ubesvaret).

## Nye spørgsmål
`data_subject_count` (small/medium/large/unknown – unknown og ubesvaret ⇒ stort omfang) og `data_combination` (bool).

## `AISystem.dpia`
`Dpia(id, status: draft|dpo_review|approved, sections{description,purpose,necessity,measures,data_subjects_views},
risks[DpiaRisk(id,title,description,likelihood,severity,measures,residual_likelihood,residual_severity)],
dpo_name, dpo_advice, prior_consultation, screening_at_creation, created_at, approved_by, approved_at, review_due)`

Overgange: draft → dpo_review (afsnit + foranstaltninger + restrisiko) → approved (DPO-rådgivning; ved høj restrisiko
reference til art. 36-høring). approved → draft (genåbning med begrundelse). Godkendelse sætter GDPR-ART35 til
implementeret og `review_due` = nu + systemets revurderingsinterval.

## Revisionsspor
`dpia.created`, `dpia.updated` (ændrede felter), `dpia.status` (gammel/ny, note, evt. kravstatus).

## Målsystemer
Decision Focus-aktivet får `dpia_required`, `dpia_id`, `dpia_status`, `dpia_review_due`. Selve DPIA'en bliver i governance-store.

## Fortolkning: sårbare registrerede (WP248 kriterium 7) – ændret 12.12.2026
Medarbejdere tæller kun som sårbare, når behandlingen handler om dem som medarbejdere
(`use_cases` ∋ `recruitment_hr` eller `employee_monitoring`). Medarbejdere, der blot bruger et værktøj, tæller
ikke. Syge og personer med nedsat erhvervsevne (`claims_disability`, `claims_health`) tæller altid.
Tidligere udløste `data_subjects` ∋ `employees` kriteriet alene. Fortolkningen skal godkendes af DPO.
