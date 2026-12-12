# Integrationer

Synkronisering kræver en færdig og bekræftet registrering (specs/009) – et ufærdigt billede (fx risikoklasse
"undetermined") sendes ikke.

## ServiceNow (klar til opkobling – ikke testet mod en rigtig instans)
Table API. Opret følgende felter på `cmdb_ci_business_app` (eller ret tabel i settings):

| Felt | Type | Indhold |
|---|---|---|
| `u_ai_system` | True/False | Markerer CI som AI-system |
| `u_ai_governance_id` | String | Id i governance-store (`AIS-…`) |
| `u_ai_act_risk_class` | Choice | out_of_scope, prohibited, high, limited, minimal |
| `u_ai_act_role` | Choice | deployer, provider_and_deployer |
| `u_dora_cif` | Choice | yes, no, unknown |
| `u_dora_third_party` | True/False | |
| `u_ai_hosting` | Choice | on_prem, eu_cloud, non_eu_cloud, mixed |
| `u_ai_governance_tier` | Integer | 1-3 |
| `u_ai_incident_reporting` | True/False | AI Act art. 73-pligt |

Anbefalede ServiceNow-regler (konfigureres i ServiceNow):
- Change-model "AI-modelændring" med godkendelse fra AI-governance for CI'er med `u_ai_system=true`.
- Hændelseskategori "AI" + business rule, der på `u_ai_act_risk_class=high` opretter opgave til Compliance
  for vurdering efter AI Act art. 73 og DORA art. 18.

Service-bruger kræver læs/skriv på CI-tabellen og `cmdb_rel_ci`, læs på `cmdb_ci_service` og `cmdb_rel_type`.

## Decision Focus (fil som standard)
`aigov export <ID> --target decision_focus` giver `<ID>_asset.json` og `<ID>_requirement_assessments.csv`
(semikolon-separeret, UTF-8 med BOM til Excel). Til REST: sæt `mode: rest` og endpoints i settings efter
aftale med leverandøren.

## ARIS (fil som standard)
`aigov export <ID> --target aris` giver objekt-JSON og proceslink-CSV til import via ARIS-script.
Opret brugerdefinerede attributter `AT_AI_GOVERNANCE_ID`, `AT_AI_RISK_CLASS`, `AT_AI_HUMAN_OVERSIGHT`,
`AT_AI_FALLBACK` i metamodellen. REST-stier i settings skal verificeres mod jeres ARIS-version.

## Åbne afklaringer
Se `specs/001-ai-governance-intake/checklists/requirements.md`.
