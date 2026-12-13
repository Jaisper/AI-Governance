# Plan – 012

## Constitution Check
- I (deterministisk): `classify`/`derive` er uændret rene funktioner; livscyklus-tjekket genberegner i hukommelsen
  og sammenligner fingeraftryk. ✔
- II (sporbarhed): bortfald og genberegninger logges (`approval.needs_review`, `classification.reassessed`) med
  regelversion og årsag. Art. 111(2) bliver en registreret beslutning. ✔
- III (konservativ): forældede vurderinger blokerer sync; overgangsreglen kræver Legal; modstrid → `inconsistent`. ✔
- IV (regulering som data): nye konsistenstjek og spørgsmålet `pilot_real_use` ligger i YAML. ✔
- V (dataminimering): målsystemerne får kun en ny statusværdi (`needs_review`). ✔
- VI (revisionsspor): se II. ✔
- VII (sikker integration): sync blokeres ved forældet vurdering. ✔
- VIII (tests): nye tests i `tests/test_lifecycle.py`; ændrede tests begrundes i rapporten. ✔

## Design
- Ny `lifecycle.py`: `recompute(system, as_of)` (flyttet fra service), `dpia_basis`, `artefact_basis`,
  `apply_approvals(system)`, `fingerprint(system)`, `assessment(system, today)`.
- `models.py`: `Dpia`/`Artefact` + `approved_basis`, `needs_review`; `Decision` + `dpo_name`.
- `classification.py`: art. 111(2) som tilstand (`ai_act.art111_2_status`, `ai_act.art111_2_basis`);
  `status_from(issues)`.
- `service.py`: gem grundlag ved godkendelse; `reassess()`; beslutningstypen `art111_2`; DPO-navn.
- `sync.py`: blokér ved forældet vurdering. `mapping.py`: `needs_review`.
- API/UI/CLI/demo: forældet-banner med "Genberegn", "Skal genbekræftes" på dokumenter, beslutningskort for
  art. 111(2), DPO-navn i DPIA-beslutningen.
