# Spec 020 – Værn mod formelinjektion i CSV- og regnearkseksport

**Status:** Implementeret · **Kilde:** fund S11 i `docs/teknisk/10-kendte-begraensninger.md` (fundet under specs/019)

## Problem
Udløste dokumenter kan eksporteres som CSV (ét dokument eller et samlet register, fx art. 30-fortegnelsen) og kopieres
som tabulatorsepareret linje til et regneark. Afsnittene er fritekst. Begynder en celle med `=`, `+`, `-` eller `@`,
kan Excel fortolke den som en formel, når filen åbnes eller linjen indsættes (CSV/formelinjektion, OWASP).
En formel kan fx hente data fra andre ark eller åbne et link.

## Krav
- **FR-1** Alle celler i `artefacts.to_csv` (overskrifter og værdier), der begynder med `=`, `+`, `-`, `@`, tabulator
  eller vognretur, får et foranstillet `'`, så regnearket viser teksten i stedet for at beregne den.
- **FR-2** Det samme gælder `artefacts.to_tsv` (kopiér til regneark).
- **FR-3** Øvrige celler eksporteres uændret; CSV-formatet (semikolon, BOM, citering af linjeskift) er uændret.
- **FR-4** Tests dækker begge eksportformer og alle tegn i FR-1.

## Uden for omfang
`connectors/base.write_csv` skriver integrationsfiler til målsystemer (ARIS, Decision Focus), som indlæses
maskinelt. Her ville et `'` ændre data i målsystemet, og felterne er begrænset af `data_ownership.yaml`
(statuskoder, id'er og procesnavne). De ændres ikke.

## Accept
- En værdi som `=HYPERLINK("http://x","klik")` eksporteres som `'=HYPERLINK(...)`.
- `ruff`, `pytest` og golden master er grønne; regelversionen er uændret.
