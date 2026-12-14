# Tasks – 019 Klar til formel kodegennemgang

- [X] T1 Spec, plan, tasks; golden master (FR-1)
- [X] T2 `classify()` i navngivne trin (FR-2)
- [X] T3 FastAPI-ruter fra `_ROUTES` (FR-3)
- [X] T4 `app.js` i ES-moduler (FR-4)
- [X] T5 Modulhoveder, docstrings, kommentarer (FR-5)
- [X] T6 Ruff, dækning i CI, PR-skabelon, CODEOWNERS-forslag, kapitel 11 (FR-6); teknisk dokumentation opdateret

## Verifikation
- Golden master: 0 af 3.012 tilfælde afviger; regelversion `58501d3f8092` uændret.
- `ruff check .` grøn; `pytest --cov`: 367 bestået, 1 sprunget over, grendækning 85 %.
- Webfladen: HTML'en for 21 skærme sammenlignet før/efter modulopdelingen (identisk), ingen konsolfejl; nyt system,
  gem svar og søgning afprøvet på server og i den byggede Pages-demo.
- Fund under arbejdet: CSV-eksporten mangler værn mod formelinjektion – registreret som S11 i kapitel 10.
