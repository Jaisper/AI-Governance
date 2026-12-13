# Plan – 011

## Constitution Check
- I (deterministisk): `classify(answers, decisions, as_of)` og `derive(classification, previous, as_of)` er rene
  funktioner af svar, registrerede beslutninger, dato og vidensbase. Ingen LLM. ✔
- II (sporbarhed): alle nye regler har reference; krav har `source_type`, `verification` og `interpretation`
  (spec-afsnit). `docs/traceability.md` genereres fra YAML og testes for at være ajour. ✔
- III (konservativ): ukendte svar → strengeste rimelige antagelse + åbent punkt; modstrid → `inconsistent`;
  juridiske skøn → `pending_legal_review`. Art. 6(3) og DPIA-fravalg kræver en registreret menneskelig beslutning. ✔
- IV (regulering som data): nye regler i `knowledge/` (forbud, konsistenstjek, hændelser, DPIA-lag, datoer).
  Python indeholder kun motoren og navngivne fakta (data-model.md). ✔
- V (dataminimering): ServiceNow får hændelsesreglen (tekst) i stedet for et boolesk felt; ingen nye persondata. ✔
- VI (revisionsspor): beslutninger skrives som `decision.recorded`; bortfald ved ændrede svar logges ved genberegning. ✔
- VII (sikker integration): sync blokeres ved `inconsistent`. ✔
- VIII (tests): ≥ 30 nye adversariske tests (T01-T66 fra review); eksisterende tests med forkerte juridiske
  antagelser ændres med begrundelse. ✔

## Design
- `models.py`: `Requirement` + `applies_from`, `applies_until`, `transitional`, `source_type`, `verification`,
  `verified_on`, `interpretation`, `preparation`, `scope`. `Obligation` + `applicability`, `applies_from`,
  `source_type`, `verification`, `definition_hash`, `status_hash`, `reconfirm`, `preparation`.
  `Classification` + `as_of`, `rule_version`, `status`, `issues`. Ny `Decision`; `AISystem.decisions`.
  `DpiaRisk` scores valgfri + `proposed`; `Dpia` + `residual_high_risk`, `residual_rationale`.
- `knowledge.py`: dokumentdefaults (`defaults:`) pr. reguleringsfil; `rule_version()`; `incident_rules()`.
- `classification.py`: konsistenstjek før klassifikation, rollemængde, art. 5-syntetisk indhold, art. 6(3)-tilstand,
  art. 111(2), art. 22 (SCHUFA), status/issues. `dpia.py`: fire lag, kontrollørbeslutning, risikometode.
- `obligations.py`: `as_of`, anvendelighed, genbekræftelse.
- `incidents.py`: rollebestemte pligter ved alvorlig hændelse.
- `service.py`: `record_decision(kind, ...)`; DPIA-godkender ≠ DPO; blokering ved `inconsistent`.
- API/UI: beslutninger (art. 6(3), DPIA-screening), status, "Gælder fra", kildetype, genbekræftelse,
  restrisikobeslutning.
- `scripts/build_traceability.py` → `docs/traceability.md`.
