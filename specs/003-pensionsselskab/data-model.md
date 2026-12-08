# Data Model: nye og ændrede fakta (feature 003)

Supplerer [001 data-model](../001-ai-governance-intake/data-model.md). Fjernet: `use.credit`, `use.consumer_credit`,
`use.capital_model`, `use.insurance`.

| Fakta | Type | Afledning | Hjemmel |
|---|---|---|---|
| `pen.life_health_cover` | bool | tegning ∩ dækning ∈ {death, disability, critical_illness, health, premium_waiver}; uoplyst ⇒ true | AI Act bilag III 5(c) |
| `use.underwriting` | bool | `underwriting_life_health` i use_cases | Solvens II, FAL, EIOPA |
| `use.claims` | bool | `claims_disability` eller `claims_health` | FIL § 43 |
| `use.pension_advice` | bool | `pension_advice` | IDD |
| `use.actuarial` | bool | `actuarial` | Solvens II art. 48 |
| `use.investment` | bool | `investment` | Solvens II art. 132 |
| `use.aml` | bool | `aml_monitoring` | Hvidvaskloven |
| `use.marketing` | bool | `marketing` | IDD art. 25 |
| `use.hr` | bool | `recruitment_hr` eller `employee_monitoring` | AI Act bilag III 4 |
| `dk.fal3a_risk` | bool | tegning og `genetic_family_history` ≠ false (uoplyst ⇒ true) | FAL § 3 a |
| `sii.provisions_impact` | bool | `affects_provisions`; aktuarmodel uden svar ⇒ true | Solvens II art. 48, 82 |
| `sii.key_function` | str\|None | `key_function` | Solvens II art. 44-48 |
| `gdpr.special_categories` | bool | personoplysninger og `special_categories` | GDPR art. 9 |
| `fin.decision_model` | bool | tegning, skader, rådgivning, aktuar, investering, svindel, hvidvask | Modelrisiko |

DPIA-udløser tilføjet: vurdering af erstatningskrav (skadesbehandling, der påvirker personer).

## Nye spørgsmål
`insurance_lines` (multichoice, ved tegning/skader, → Decision Focus), `genetic_family_history` (bool, ved tegning),
`affects_provisions` (bool, ved aktuar/investering), `key_function` (choice, → Decision Focus).
