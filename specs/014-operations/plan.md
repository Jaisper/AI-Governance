# Plan – 014

## Constitution Check
- I (deterministisk): `classify` er fortsat en ren funktion; `provisional` er et eksplicit argument, og
  alternativerne er afgrænsede (≤ 32). ✔
- II (sporbarhed): verifikation er eksplicit pr. krav; `fasttrack.migrated` og `dpo_user` logges. ✔
- III (konservativ): nye krav er `unverified`; en beslutning holder kun foreløbigt og kun, hvis grundlaget kan
  genskabes; et ændret svar får den stadig til at bortfalde. ✔
- IV (regulering som data): fasttrack-dækning og hændelsespligter ligger i YAML; DPO'er i konfigurationen. ✔
- V (dataminimering): ingen nye felter til målsystemer. ✔
- VI (revisionsspor): transaktioner sikrer én lineær hash-kæde; versionskonflikter afvises. ✔
- VII (sikker integration): størrelsesgrænser i API'et. ✔
- VIII (tests): `tests/test_operations.py`; ændrede tests begrundes i rapporten. ✔

## Design
- `store.py`: `_tx()` (`BEGIN IMMEDIATE`, busy timeout 30 s), `ConflictError`.
- `knowledge.py`: `VERIFICATION_KEYS` og kontrol i `requirements()`; `normative()` med spørgsmålstekst og
  pladsholdere.
- `classification.classify(provisional=…)`; `lifecycle`: `pending_questions`, `provisional_decisions`,
  foreløbige godkendelser, `recompute` → `(excluded, newly, migrated)`, konkrete årsager i `assessment`.
- `fasttrack.migrate()`; nye `platform_coverage`-poster i `knowledge/intake/fasttrack.yaml`.
- `service`: `dpo_roles`, `resolve_dpo`, `is_dpo_actor`, `substantive`, `reference_value`.
- `incidents.overview()`; API-rute, UI-kort og dossierafsnit.
- `web/api.check_size()` i både `dispatch` og FastAPI.

## Data-model
| Felt | Type | Betydning |
|---|---|---|
| `Decision.dpo_user` | str | Login på den rådgivende DPO (fra `roles.dpo`) |
| `Dpia.dpo_user` | str | Login på den DPO, der har rådgivet om DPIA'en |
| `store.ConflictError` | undtagelse | Systemet er gemt af en anden siden indlæsning |
| `classify(provisional=…)` | frozenset[str] | Beslutninger, der gælder foreløbigt (FR-1) |
| missing answer `{kind}_decision_provisional` | åbent punkt | Beslutningen gælder foreløbigt |
