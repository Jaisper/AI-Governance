# Implementation Plan: Tilpasning til pensionsselskab

**Branch**: `003-pensionsselskab` | **Spec**: [spec.md](spec.md)

## Approach
Ingen arkitekturændring. Tilpasningen sker primært i vidensbasen (constitution IV) og i klassifikationens
sektorfakta. Bankspecifikt indhold fjernes (findes i git-historikken, branch `002-web-ux`).

## Constitution Check
| Princip | Opfyldelse |
|---|---|
| I Deterministisk | 5(c)-afledning er regelbaseret (anvendelse + dækninger) |
| II Sporbarhed | Nye konklusioner har hjemmel; nye krav har reference |
| III Konservativ | Uoplyste dækninger ⇒ 5(c); FAL § 3 a ⇒ kritisk krav |
| IV Regulering som data | `pension.yaml`; kun fakta-afledning i Python |
| V Dataminimering | Nye felter kun til Decision Focus, hvor de bruges |
| VIII Tests | Nye referencescenarier og tests |

## Changes
| Fil | Ændring |
|---|---|
| `knowledge/regulations/financial_sector.yaml` | Slettes → `pension.yaml` |
| `knowledge/intake/questionnaire.yaml` | Pensionsanvendelser + 4 nye spørgsmål |
| `knowledge/mappings/data_ownership.yaml` | `insurance_lines`, `key_function` til Decision Focus |
| `src/ai_governance/classification.py` | 5(c)-logik, nye sektorfakta, DPIA-udløsere |
| `config/settings.example.yaml` | Organisationsprofil for pensionsselskab |
| `src/ai_governance/views.py`, `web/static/*` | Områdelabel, sektorflag, organisationsnavn |
| `src/ai_governance/intake/agent.py` | Systemprompt for pension |
| `examples/` | 4 pensionsscenarier |
| `tests/` | Opdaterede og nye tests |
