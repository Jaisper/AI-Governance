# AI Governance – Constitution

Gældende for al specifikation, planlægning og implementering i dette repo.

## Kerneprincipper

### I. Deterministisk regulatorisk vurdering
Klassifikation (AI Act-risikoklasse, DORA-kritikalitet, GDPR-udløsere) og afledning af krav sker
regelbaseret og reproducerbart. Samme input giver altid samme resultat. LLM-agenten indsamler,
forklarer og foreslår – den træffer aldrig den regulatoriske afgørelse.

### II. Sporbarhed til retsgrundlag
Hver konklusion har en begrundelse med henvisning til artikel/bestemmelse. Hvert krav i
vidensbasen har reference, kontrol, evidens og ejer-system. Ingen "skjulte" regler i koden.

### III. Konservativ ved usikkerhed
Manglende eller "ved ikke"-svar tolkes til den strengeste rimelige konsekvens og registreres som
åbent punkt. Systemet må aldrig give et falsk grønt lys.

### IV. Regulering som data
Krav, spørgeskema, dataejerskab og tidslinje vedligeholdes i YAML under `knowledge/` af
Compliance – ikke i Python. Ændringer i vidensbasen kræver review af Compliance og tests.

### V. Dataminimering mod målsystemer
Governance-store er system of record for hele AI-dossieret. ServiceNow, Decision Focus og ARIS
får kun de felter, der er eksplicit mappet i `knowledge/mappings/data_ownership.yaml`.

### VI. Manipulationssikret revisionsspor
Alle ændringer skrives til et append-only, hash-kædet revisionsspor med aktør, tidspunkt og
før/efter-værdier. Svar hentet fra eksterne systemer er ubekræftede, indtil et menneske bekræfter.

### VII. Sikker integration
Synkronisering er dry-run som standard; skrivning kræver eksplicit `--apply`. Hemmeligheder
læses fra miljøvariabler, aldrig fra repo. Ingen personoplysninger i logs eller prompts ud over det
nødvendige.

### VIII. Testdisciplin
Hver regel i klassifikationen og hvert krav i vidensbasen dækkes af tests. Referencescenarier
(TAE-helbredsvurdering, TAE-sagsbehandling, pensionsassistent, levetidsmodel, forbudt praksis,
art. 6(3)-undtagelse) skal altid bestå.

## Rammer
- Målgruppe: dansk pensionsselskab (livsforsikringsselskab under Solvens II). Sektorkrav ligger i
  `knowledge/regulations/pension.yaml`; andre sektorer kræver en ny feature-spec.
- Sprog: brugerrettet tekst på dansk; kode og identifikatorer på engelsk.
- Spørgsmål stilles til forretningsfolk, der sidder i førersædet, også når Legal og DPO hjælper: hverdagssprog,
  ingen lovhenvisninger eller fagudtryk i selve spørgsmålet. Lovgrundlaget står i `reference` og »Hvorfor spørger
  vi?«, og nødvendige fagudtryk forklares i hjælpeteksten (feature 022).
- Python ≥ 3.10, få afhængigheder (pydantic, PyYAML, requests; `anthropic` valgfri).
- Lovtekst i bevægelse (fx Digital Omnibus) markeres `verify: true` og må ikke hardkodes.

## Governance
Constitution går forud for øvrige konventioner. Ændringer kræver begrundelse i PR og
versionsbump nedenfor.

**Version**: 1.2.0 | **Ratified**: 2026-12-08 | **Last Amended**: 2026-12-15

- 1.2.0: Spørgsmål i hverdagssprog til forretningen (feature 022).
- 1.1.0: Målgruppe fastlagt til pensionsselskab; referencescenarier opdateret (feature 003).
