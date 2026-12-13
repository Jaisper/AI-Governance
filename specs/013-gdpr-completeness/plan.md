# Plan – 013

## Constitution Check
- I (deterministisk): `classify` er fortsat en ren funktion; regelversionen er et deterministisk hash. ✔
- II (sporbarhed): nye krav har kildetype, verifikation og reference; `criteria_rationale` logges i
  `decision.recorded`; CHANGELOG for regelversioner. ✔
- III (konservativ): "ved ikke" om børn antages som ja; brud vurderes altid ved personoplysninger. ✔
- IV (regulering som data): spørgsmål, kriterier, risici, krav og hændelsespligter ligger i YAML. ✔
- V (dataminimering): ét nyt boolsk felt til ServiceNow. ✔
- VI (revisionsspor): se II. ✔
- VII (sikker integration): uændret. ✔
- VIII (tests): `tests/test_gdpr_completeness.py`; ændret test af art. 49(2) begrundes i rapporten. ✔

## Design
- `knowledge/intake/questionnaire.yaml`: `minors_affected`. `knowledge/gdpr/dpia.yaml`: kriterium 7 og
  `decisive_answers`. `knowledge/gdpr/dpia_risks.yaml`: `minors`. `knowledge/regulations/*.yaml`: nye krav.
  `knowledge/rules/incidents.yaml`: `gdpr_breach`. Eksempler og fasttrack besvarer `minors_affected`.
- `classification.py`: `subjects.minors`; art. 49(2) som åbent punkt; tekst ved fravalg af formodning.
- `incidents.py`: GDPR-sporet. `knowledge.py`: `normative()`, `rule_version_of()`, `EDITORIAL_KEYS`.
- `models.Decision.criteria_rationale`; `service._record_decision(criteria_rationale=…)`; API og UI-modal.
- `dpia.render` og `report.render` viser begrundelserne.

## Data-model
| Faktum | Type | Betydning |
|---|---|---|
| `subjects.minors` | bool | Børn under 18 kan berøres (ja/ved ikke/ikke besvaret ⇒ true) |
