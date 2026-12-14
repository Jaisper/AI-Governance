# Plan – 015

## Constitution Check
- I (deterministisk): nye fakta beregnes i `classify` fra svar; ingen ny ikke-determinisme. ✔
- II (sporbarhed): krav med reference, kildetype og verifikation; dokumenter med reference pr. afsnit. ✔
- III (konservativ): "ved ikke" og manglende grundlag ⇒ overførsel og TIA; uafklaret leverandør ⇒ TPA. ✔
- IV (regulering som data): spørgsmål, krav og dokumenttyper i YAML. ✔
- V (dataminimering): de nye svar sendes ikke til målsystemer. ✔
- VI (revisionsspor): uændret – dokumenter logges som de øvrige. ✔
- VII (sikker integration): uændret. ✔
- VIII (tests): `tests/test_tia_tpa.py`; den ændrede fasttrack-test begrundes. ✔

## Design
- `knowledge/intake/questionnaire.yaml`: `third_country_access`, `transfer_mechanism`.
- `classification.py`: `gdpr.third_country_transfer`, `gdpr.tia_required`, legal_review ved art. 49.
- `knowledge/regulations/gdpr.yaml`: GDPR-ART44-46, GDPR-TIA. `dora.yaml`: DORA-ART28-4.
- `knowledge/artefacts/tia.yaml`, `tpa.yaml`; `ropa.yaml` (overførsel).
- `knowledge/intake/fasttrack.yaml`: faste svar og dækning; `config/settings.example.yaml`: referencer.
- Eksempler med leverandør i EU svarer `third_country_access: "no"`.

## Data-model
| Faktum | Type | Betydning |
|---|---|---|
| `gdpr.third_country_transfer` | bool | Personoplysninger overføres til eller kan tilgås fra et tredjeland (uafklaret ⇒ true) |
| `gdpr.tia_required` | bool | Overførsel på SCC, BCR eller uafklaret grundlag (ikke art. 45 eller art. 49) |
