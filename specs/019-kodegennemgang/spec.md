# 019 – Klar til formel kodegennemgang

**Status**: Under implementering · **Dato**: 2026-12-14

## Baggrund
Koden skal gennemgås og godkendes formelt af en udvikler. Det kræver, at koden kan læses i bidder, at
hensigten står i koden, og at det kan bevises, at omstruktureringer ikke ændrer adfærd. Sikkerhedsfundene er
rettet først (specs/018), så gennemgangen sker på den rettede kode.

## Krav
- **FR-1 Adfærdsbevis (golden master).** Et fast, reproducerbart sæt svarkombinationer (referencescenarier,
  varianter af dem og tilfældige svar; med og uden menneskelige beslutninger; på flere vurderingsdatoer)
  klassificeres, og et fingeraftryk af hvert resultat gemmes i `tests/golden/classification.json`. En test
  fejler, hvis et resultat ændres. Bevidste regelændringer opdaterer filen med
  `python scripts/golden_master.py --update`, og antallet af ændrede tilfælde forklares i review.
- **FR-2 Klassifikationen i navngivne trin.** `classify()` opdeles i trin (anvendelsesområde, roller, bilag III,
  art. 6(3), art. 5, risikoklasse, gennemsigtighed, DORA, GDPR, pension/forsikring, styringsniveau), der deler
  én kontekst. Hvert trin har en docstring med retsgrundlag. Adfærden er uændret (FR-1, uændret regelversion).
- **FR-3 Én rutetabel.** FastAPI-ruterne genereres fra `_ROUTES` i `web/api.py`, så endpoint-logikken findes
  ét sted. Sikkerhedsmiddleware, størrelsesgrænser, brugeridentitet og downloads bevares. En test sikrer, at
  FastAPI og `_ROUTES` har de samme ruter.
- **FR-4 Webfladen i moduler.** `app.js` deles i ES-moduler pr. skærm uden byggetrin; demoen og serveren
  virker uændret.
- **FR-5 Hensigt i koden.** Modulhoveder, docstrings på offentlige funktioner og "hvorfor"-kommentarer ved
  invarianter (transaktioner, hashkæde, konservative defaults).
- **FR-6 Gennemgangsværktøjer.** Ruff (lint og format) og dækningsmåling i CI; PR-skabelon med
  gennemgangstjekliste; forslag til CODEOWNERS; `docs/teknisk/11-kodegennemgang.md` med gennemgangspakker i
  risikorækkefølge, tjekliste pr. modul og godkendelseslog.

## Ikke omfattet
Ændringer af regler, vidensbase eller brugerflade.

## Acceptkriterier
- `pytest` grøn; golden master: 0 afvigelser; regelversion uændret (`58501d3f8092`).
- Hvert trin kan gennemgås som en selvstændig commit.
