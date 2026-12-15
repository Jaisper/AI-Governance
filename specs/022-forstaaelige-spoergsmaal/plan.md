# Plan – 022 Spørgsmål, som forretningen kan forstå

| Krav | Hvor |
|---|---|
| FR-1, FR-3 | `knowledge/intake/questionnaire.yaml`: `text` (61 spørgsmål), `help` (24) og etiketter i `options` (7) – 64 af 74 spørgsmål berørt |
| FR-1, FR-2 | `tests/test_question_language.py` (ordliste med lovhenvisninger og fagudtryk, længde, lovgrundlag bevaret) |
| FR-6 | Afsnittenes `description` i `questionnaire.yaml`; test i `tests/test_question_language.py` |
| FR-4 | Kun etiketter ændret; nøgler og rækkefølge uændrede |
| FR-5 | Golden master-analyse på samme input (0 materielle ændringer) |
| Princip | `.specify/memory/constitution.md` 1.2.0; `CLAUDE.md` |

To eksisterende tests citerede de gamle spørgsmålstekster og er rettet til de nye (`test_gdpr_completeness.py`,
`test_operations.py`), og `test_intake.py` bruger den nye etiket for SaaS. Testenes formål er uændret.

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Ja; klassifikationen er materielt uændret |
| II. Sporbarhed | Styrket: lovgrundlaget står samlet i `reference`/`why`, og en test kræver det |
| III. Konservativ | Uændret; betydningen af svarene er bevaret, og »ved ikke« behandles som før |
| IV. Regulering som data | Ja; alt ligger i vidensbasen |
| V. Dataminimering | Uændret |
| VI. Revisionsspor | Uændret; regelversionen ændres og står i CHANGELOG |
| VII. Sikker integration | Uændret; nøglerne, der sendes til målsystemerne, er de samme |
| VIII. Testdisciplin | Ny testfil holder princippet fremover |
