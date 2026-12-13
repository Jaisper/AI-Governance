# Datamodel – 011 juridisk afhjælpning

Nye og ændrede felter, fakta og regler. Fakta sættes i `classification.py`; reglerne ligger i `knowledge/`.

## Modeller (`models.py`)

| Model | Felt | Betydning |
|---|---|---|
| `Requirement` | `applies_from`, `applies_until` | ISO-datoer for kravets anvendelse (FR-3). Erstatter `effective` |
| | `transitional` | Overgangsregel, der kan fritage eksisterende systemer (`aia_111_2`) |
| | `preparation` | Forberedende kontrol, mens kravet er fremtidigt |
| | `source_type` | `binding_eu`, `binding_dk`, `supervisory`, `supervisory_by_analogy`, `internal_policy`, `internal_interpretation` (FR-12). Påkrævet |
| | `verification`, `verified_on`, `verification_note` | `verified_primary`, `unverified` eller `pending_legal_review` |
| | `interpretation` | Henvisning til fortolkningen i spec |
| | `scope` | `system` eller `entity` (opfyldes på virksomhedsniveau, fx DORA art. 5-6) |
| `Issue` | `kind`, `id`, `message`, `reference` | `inconsistency`, `legal_review` eller `missing_answer` |
| `Classification` | `as_of`, `rule_version` | Vurderingsdato og hash af hele vidensbasen (R2-31) |
| | `status` | `inconsistent` > `pending_answers` > `pending_legal_review` > `complete` |
| | `issues` | Strukturerede åbne punkter |
| `Decision` | `kind`, `outcome`, `rationale`, `reference`, `dpo_advice`, `decided_by`, `decided_at`, `basis`, `rule_version` | Styret menneskelig beslutning. `basis` er det grundlag, beslutningen bygger på. Ændres grundlaget, bortfalder beslutningen |
| `AISystem` | `decisions` | `art6_3` og `dpia_screening` |
| `Obligation` | `applicability` | `current`, `future`, `not_applicable_transitional` |
| | `applies_from`, `preparation`, `source_type`, `verification`, `scope` | Kopieret fra kravet |
| | `definition_hash`, `status_hash`, `reconfirm` | Status sat mod en ældre kravtekst markeres til genbekræftelse |
| `DpiaRisk` | `likelihood`, `severity` | Nu `None`, indtil risikoen er vurderet |
| | `proposed`, `typical_likelihood`, `typical_severity` | Foreslåede risici er ikke scoret; typiske værdier vises som hjælp |
| `Dpia` | `residual_high_risk`, `residual_rationale` | Den dataansvarliges vurdering efter art. 36(1). Scoren advarer kun |

## Fakta (`classification.py`)

| Fakta | Type | Betydning |
|---|---|---|
| `ai_act.roles` | list | `provider`, `deployer`, `downstream_provider`, `gpai_provider` |
| `ai_act.synthetic_media_capable` | bool | Kan generere realistiske billeder, video eller lyd af personer (ikke kun ikke-eksponeringsøgende redigering) |
| `ai_act.deepfake_possible` | bool | Art. 50(4) |
| `ai_act.prohibition_pending_review` | bool | Krydstjek med udfald `pending_legal_review` – behandles som forbudt |
| `ai_act.feeds_annex_iii` | list | Bilag III-punkter, som output forbereder (`feeds_annex_iii_decision`) |
| `ai_act.biometric_verification` | bool | 1:1-verifikation (ikke bilag III pkt. 1(a)) |
| `ai_act.profiling_effective` | bool | Svaret, indbygget profilering eller uoplyst ved bilag III (konservativt) |
| `ai_act.art6_3_status` | str | `not_applicable`, `not_claimed`, `claimed`, `approved`, `rejected` |
| `ai_act.art6_3_basis` | dict | Grundlaget for undtagelsen. Beslutningen skal matche det |
| `ai_act.art6_3_derogation` | bool | Kun sand ved `approved` |
| `ai_act.legacy_111_2` | bool | Taget i brug før 2.12.2027 og ingen væsentlig designændring |
| `ai_act.interacts`, `ai_act.generates_content`, `ai_act.emotion_or_biometric_categorisation` | bool | Art. 50(1)-(3) |
| `ai_act.affects_persons`, `ai_act.workplace_use`, `ai_act.art86`, `ai_act.bias_special_categories` | bool | Udløser art. 26(11), 26(7), 86 og 4a |
| `ai_act.incident_rule` | str | `provider_art73`, `deployer_art26_5`, `dora_only` (`knowledge/rules/incidents.yaml`) |
| `gdpr.dpia_assessment` | str | `not_relevant`, `required`, `presumed_required`, `judgement_required`, `not_indicated` |
| `gdpr.dpia_status` | str | `not_relevant`, `required`, `decided_required`, `decided_not_required`, `pending_controller_decision`, `required_by_policy` |
| `gdpr.dpia_national_basis`, `gdpr.dpia_policy_basis` | list | Datatilsynets liste (lag 2) og intern politik (lag 4) |
| `gdpr.dpia_basis` | dict | Grundlaget for den dataansvarliges beslutning |
| `gdpr.art9_basis` | list | Grundlag efter art. 9(2) |
| `use.insurance_value_chain` | bool | Forsikringens værdikæde (EIOPA-BoS-25-360) |
| `pen.non_life_health`, `pen.ibip` | bool | Skadesforsikringslignende sundhedsdækning; forsikringsbaseret investeringsprodukt (IDD art. 30) |
| `sii.outsourcing`, `sii.critical_operational_function` | bool | Solvens II art. 13(28) og 49 – særskilt fra DORA |
| `dk.fal3a_risk` | bool | Gælder nu både tegning og skadesbehandling (FAL § 3 a efter LOV 638/2016) |

## Regler

- `knowledge/rules/classification.yaml`: `practice_applies_from`, `synthetic_media_capable`, krydstjek med
  `applies_from` og `outcome`, betinget `risk_gating`, `consistency_checks` og `transitional.aia_111_2`.
- `knowledge/rules/incidents.yaml`: rollebestemte hændelsesregler.
- `knowledge/gdpr/dpia.yaml`: fire lag (`mandatory`, `national_list`, `criteria` med `weight`, `policy`) og
  afledte begreber (`derived`).
- Kravfilerne: `defaults:` pr. fil (kildetype, verifikation, anvendelsesdato).

## Revisionsspor

Ny hændelse `decision.recorded` med `kind`, `outcome`, `rationale`, `reference`, `dpo_advice`, `basis` og
`rule_version`.
