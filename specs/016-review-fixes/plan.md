# Plan – 016

## Constitution Check
- I (deterministisk): klassifikationen og godkendelseskontrollen er rene funktioner af svar, beslutninger og de
  gemte værdier. ✔
- II (sporbarhed): konklusioner og art. 49-beslutninger logges; godkendelsens værdier gemmes. ✔
- III (konservativ): manglende svar ⇒ antaget overførsel; legacy-godkendelser med ændret indhold ⇒ forældede. ✔
- IV (regulering som data): udfald, intervaller og afsnit ligger i YAML. ✔
- V (dataminimering): ingen nye felter til målsystemer. ✔
- VI (revisionsspor): `artefact.updated`/`artefact.status` med `outcome`; `decision.recorded` for `gdpr_art49`. ✔
- VII (sikker integration): uændret. ✔
- VIII (tests): `tests/test_review_fixes.py`. Testhjælperen `approve` vælger en positiv konklusion. ✔

## Design
- `classification.py`: konservativ overførsel, `gdpr.transfer_unclear`, `gdpr.art49_status`/`_basis`.
- `lifecycle.py`: `basis_values`, `check_approval`, `_content_matches`; negativt udfald ⇒ issue.
- `models.py`: `approved_values` (Dpia, Artefact), `Artefact.outcome`.
- `artefacts.py`: `outcome_option`, `outcome_ok`; `problems_for` kræver konklusion; `render` viser den.
- `service.py`: `outcome` i opdatering og logning; `gdpr_art49`; `review_months`.
- UI: konklusionsvalg på dokumentsiden; kort og dialog for art. 49.

## Data-model
| Felt/faktum | Type | Betydning |
|---|---|---|
| `gdpr.transfer_unclear` | bool | Overførsel antaget, fordi placering eller adgang ikke er afklaret |
| `gdpr.art49_status` | str | not_applicable / claimed / approved / rejected |
| `gdpr.art49_basis` | dict | Grundlaget for art. 49-beslutningen |
| `Artefact.outcome` | str | Struktureret konklusion (`outcome.options`) |
| `approved_values` | dict | De værdier, godkendelsen bygger på |
