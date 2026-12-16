# Plan – 025 Dokumentskabeloner

| Krav | Hvor |
|---|---|
| FR-1 | `knowledge/artefacts/scope.yaml`, `legal_basis.yaml`, `deployer_input.yaml`, `employee_info.yaml`, `annex_iv.yaml`, `conformity.yaml`, `gpai.yaml`, `misuse_safeguards.yaml` (ingen kodeændring i dokumentmotoren) |
| FR-2 | `knowledge/intake/fasttrack.yaml` (`platform_coverage` → `legal_basis`); `config/settings.example.yaml` |
| FR-3 | `tests/test_document_templates.py` (`test_every_governance_requirement_has_a_template`) |
| FR-4 | `views.TARGETS`-etiketten, `report.SYSTEM_LABEL`, `integration.js`, eksempeldossieret |
| FR-5 | `docs/guide/06-dokumenter.md`, `docs/guide/10-roller.md` |
| Tests | `tests/test_document_templates.py` (11); `tests/test_fasttrack.py` forventer den nye platformdækning |

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Klassifikationen er uændret (golden master 0 af 3012) |
| II. Sporbarhed | Hvert afsnit har `reference`; godkendelsen logges med dokument-id som henvisning |
| III. Konservativ | `[angiv …]` blokerer godkendelse; »ikke AI-system« ændrer ikke klassifikationen |
| IV. Regulering som data | Ja; alle skabeloner er YAML i vidensbasen |
| V. Dataminimering | Uændret; dokumenterne bliver i AI Governance |
| VI. Revisionsspor | Uændret mekanisme |
| VII. Sikker integration | Uændret; eksport bruger samme værn |
| VIII. Testdisciplin | Invarianttest for dækning af krav; tests for udløsning, afsnit og godkendelse |
