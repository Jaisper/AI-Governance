# Data Model

Se `src/ai_governance/models.py` for den autoritative definition.

```mermaid
erDiagram
  AISystem ||--o{ Answer : har
  AISystem ||--o| Classification : har
  AISystem ||--o{ Obligation : "gældende krav"
  Obligation }o--|| Requirement : "afledt af"
  AISystem ||--o{ AuditEvent : logges
  AISystem ||--o{ SyncState : "synkroniseret til"
```

| Entitet | Felter | Regler |
|---|---|---|
| AISystem | id (`AIS-XXXXXXXX`), version, answers, classification, obligations, external_refs | version +1 ved hver gemning |
| Answer | value, source, confirmed, note, recorded_at | source≠user/import ⇒ confirmed=false |
| Classification | facts, rationale[], governance_tier (1-3), review_interval_months, open_points[] | genberegnes ved hvert svar |
| Requirement | id, regulation, reference, title, summary, applies_when, control, evidence[], system_of_record, operational_system, severity, effective | id unik på tværs af filer |
| Obligation | requirement_id, …, status | status bevares ved genberegning |
| AuditEvent | seq, ts, system_id, actor, action, payload, prev_hash, hash | hash = sha256(kanonisk JSON inkl. prev) |
| SyncState | system_id, target, external_id, payload_hash, synced_at | uændret hash ⇒ skip |

## Klassifikationsfakta (bruges i `applies_when`)
`ai_act.in_scope, ai_act.scope_review_needed, ai_act.is_provider, ai_act.is_deployer, ai_act.role,
ai_act.uses_gpai, ai_act.gpai_provider, ai_act.annex_iii, ai_act.risk_class
(out_of_scope|prohibited|high|limited|minimal), ai_act.art6_3_derogation, ai_act.transparency_obligation,
ai_act.serious_incident_reporting, dora.in_scope, dora.supports_cif, dora.cif_unknown, dora.third_party,
gdpr.personal_data, gdpr.art22, gdpr.dpia_required, use.credit, use.consumer_credit, use.capital_model,
use.investment, use.aml, use.insurance, use.hr, fin.decision_model`
