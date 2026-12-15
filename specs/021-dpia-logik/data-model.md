# Datamodel – 021 Skærpet DPIA-logik

## Fakta (`classification.py`)

| Faktum | Trin | Betydning |
|---|---|---|
| `gdpr.inherent_profiling` | `_profiling` | Anvendelsen er i sig selv profilering efter GDPR art. 4(4) (`gdpr_profiling.inherent`). Sættes kun, når det er sandt (F4) |
| `ai_act.profiling_effective` | `_profiling` | Ændret: omfatter nu også `gdpr.inherent_profiling` og ubesvaret profilering ved `gdpr_profiling.presumed` (F4) |

## Regler (`knowledge/rules/classification.yaml`)

| Nøgle | Betydning |
|---|---|
| `gdpr_profiling.inherent.use_cases` | Anvendelser, der altid er profilering; svaret "nej" tilsidesættes |
| `gdpr_profiling.presumed.use_cases` | Anvendelser, hvor profilering antages, når svaret mangler |

## Issues

| Id | Art | Betydning |
|---|---|---|
| `dpia_decision_unknown_answers` | `legal_review` | En "ingen høj risiko"-beslutning er truffet med ukendte afgørende svar og lægges ikke til grund (F8) |
