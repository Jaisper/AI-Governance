# Plan – 017 Teknisk dokumentation

## Tilgang
Dokumentationen skrives ud fra kildekoden (moduler, ruter, workflows), testene (antal og emner), specs 001–016
og git-historikken (36 commits 8.–14.12.2026). Påstande om adfærd er afprøvet mod koden, fx at JSON-API'et
afviser `text/plain`-kroppe (422), og at OpenAPI-dokumentationen er åben på `/api/docs`.

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Uændret – kun visning af dokumentation |
| II. Sporbarhed | Dokumentationen henviser til specs, moduler og tests |
| III. Konservativ ved usikkerhed | Kendte begrænsninger beskrives, ikke bortforklares |
| IV. Regulering som data | Uændret – vidensbasen røres ikke; regelversionen er uændret |
| V. Dataminimering | Uændret |
| VI. Revisionsspor | Hash-kædens styrke og grænser beskrives |
| VII. Sikker integration | Hemmeligheder, dry-run og netværk beskrives; ingen hemmeligheder i dokumenterne |
| VIII. Testdisciplin | Teststrategi og -dækning beskrives; `pytest` køres før commit |

## Visning i appen (FR-6)
`guide.py` genbruges: indlæsning og søgning tager en mappe (`TECH_DIR`). `app.js` viser begge dokumentsæt med
samme læser (`BOOKS`). Markdown-visningen får kodeblokke og citater; Mermaid vises som kilde (ingen
tredjepartsbiblioteker). Tests i `tests/test_tech_docs.py`.

## Struktur
`docs/teknisk/README.md` + 10 kapitler (se tasks). README og `docs/arkitektur.md` linker hertil.
