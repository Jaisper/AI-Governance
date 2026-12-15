# Plan – 023 Slettefrister

| Krav | Hvor |
|---|---|
| FR-1, FR-2 | `knowledge/artefacts/ropa.yaml`, afsnittet `retention` (`kind: text`, `value_mode: all`, fem varianter) |
| FR-3 | `artefacts._TODO`, `artefacts.has_todo`, `artefacts.problems_for` |
| FR-4 | `artefacts.suggest`; `knowledge/artefacts/README.md` |
| FR-5 | `lifecycle._content_matches` |
| Tests | `tests/test_artefacts.py` (3 nye; hjælperen `fill_required` udfylder også `[angiv …]`; prefill-testen forventer skabelonen) |

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Ja; skabelonen afhænger kun af fakta og svar |
| II. Sporbarhed | Logs-linjen henviser til AI Act art. 26(6); afsnittet til art. 30(1)(f) |
| III. Konservativ | Ja; dokumentet kan ikke godkendes med ufyldte frister |
| IV. Regulering som data | Ja; skabelonen ligger i `ropa.yaml` |
| V. Dataminimering | Uændret |
| VI. Revisionsspor | Uændret |
| VII. Sikker integration | Uændret; CSV-værnet mod formler gælder også det nye indhold |
| VIII. Testdisciplin | Nye tests for varianter, blokering og standardadfærden |
