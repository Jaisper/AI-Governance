# 023 – Forudfyldt skabelon til slettefrister (art. 30)

**Status:** Implementeret · **Dato:** 15.12.2026

## Baggrund
Feltet »Slettefrister« i art. 30-inputtet var en tom linje uden format. Art. 30(1)(f) kræver »om muligt de forventede
tidsfrister for sletning af de forskellige kategorier af oplysninger«. Fristen skal altså angives pr. datakategori og
være konkret (en periode fra en hændelse eller et klart kriterium). For AI-systemer er output, logs og trænede modeller
let at glemme.

## Krav
- **FR-1** Feltet forudfyldes med én linje pr. datakategori, adskilt af semikolon, i formatet
  `Kategori: frist fra hændelse (grundlag)`:
  - Input og output – altid.
  - Logs – altid. Gælder AI Act art. 26(6) (højrisiko, idriftsætter), står minimum 6 måneder og dokumentationspligten
    efter finansiel regulering i linjen.
  - Trænings- og kalibreringsdata og den trænede model – når virksomheden selv udvikler, træner eller væsentligt
    ændrer modellen (udbyder, egenudviklet, open source eller væsentlig ændring).
- **FR-2** Selve fristerne kommer fra selskabets slettepolitik og angives som `[angiv …]`. Løsningen foreslår ikke
  konkrete frister.
- **FR-3** Et dokument med et ikke-udfyldt `[angiv …]` kan ikke sendes til gennemgang eller godkendes. Fejlbeskeden
  nævner afsnittet og felterne.
- **FR-4** Dokumentmotoren får `value_mode: all`: alle matchende varianter sammensættes med semikolon. Uden den
  bruges fortsat første match.
- **FR-5** Et afsnit, hvis forslag er en skabelon med `[angiv …]`, indgår ikke, når en ældre godkendelse
  sammenlignes med det, registreringen giver i dag (specs/016 FR-2). Brugerens udfyldte frister er ikke indhold fra
  registreringen.

## Afgrænsning
Kun art. 30-inputtet. Andre dokumenttyper kan bruge `[angiv …]` og `value_mode: all` senere.

## Golden master og regelversion
Klassifikationen er uændret (0 af 3012). Dokumenttypen er en del af vidensbasen, så regelversionen ændres fra
`df9110341bdc` til `ab06fe01099a` (CHANGELOG).
