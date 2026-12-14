# Plan – 020 Værn mod formelinjektion

## Tilgang
| Krav | Hvor |
|---|---|
| FR-1, FR-3 | `artefacts.py`: ny `_safe_cell(value)`; `to_csv` sender header og rækker gennem den |
| FR-2 | `artefacts.py`: `to_tsv` bruger `_safe_cell` efter normalisering af blanktegn |
| FR-4 | `tests/test_artefacts.py` |
| Dokumentation | `docs/teknisk/10` (S11 rettet), `docs/teknisk/11` (P7), `docs/teknisk/02` hvis eksport er beskrevet |

Både enkeltdokument (web og CLI `aigov doc --csv`) og samlet register (`export_all`) går gennem `to_csv`, så én
rettelse dækker alle CSV-veje.

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Uændret; klassifikationen røres ikke (golden master) |
| II. Sporbarhed | Uændret |
| III. Konservativ | Ja: hellere en ekstra apostrof end en formel, der udføres |
| IV. Regulering som data | Vidensbasen røres ikke; regelversionen er uændret |
| V. Dataminimering | Uændret |
| VI. Revisionsspor | Uændret; de gemte afsnit ændres ikke, kun eksporten |
| VII. Sikker integration | Styrket: eksporterede filer kan ikke udføre formler |
| VIII. Testdisciplin | Ny test for alle farlige tegn i begge formater |
