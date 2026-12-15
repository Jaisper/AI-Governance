# 022 – Spørgsmål, som forretningen kan forstå

**Status:** Implementeret · **Dato:** 15.12.2026

## Baggrund
Registreringen udfyldes af systemejere og andre forretningsfolk. Legal, DPO og compliance hjælper, men det er
forretningen, der sidder i førersædet og svarer. Mange spørgsmål var skrevet i lovens og IT's sprog: artikelhenvisninger
(art. 9, art. 6(3), art. 49(2)), fagudtryk (registrerede, fysiske personer, retsvirkning, syntetisk, IBIP,
general-purpose, CI, CMDB) og lange sætninger. Det gør svarene usikre, og usikre svar giver forkerte vurderinger.

## Princip
Spørgsmålet stilles i hverdagssprog. Lovgrundlaget står i `reference` og »Hvorfor spørger vi?« (`why`), og et
fagudtryk, der er nødvendigt for at svare, forklares i hjælpeteksten. Princippet er indført i constitution (1.2.0).

## Krav
- **FR-1** Spørgsmålsteksten (`text`) indeholder ingen lovhenvisninger (art., §, AI Act, GDPR, DORA, Solvens II) og
  ingen af de udpegede fagudtryk. Den er højst 150 tegn.
- **FR-2** Hvert spørgsmål har fortsat sit lovgrundlag i `reference` eller `why`.
- **FR-3** Svarmuligheder skrives også i hverdagssprog. Henvisninger bevares kun ved de spørgsmål om juridisk grundlag,
  som Legal/DPO besvarer (art. 9(2), databeskyttelsesloven § 8, overførselsgrundlag).
- **FR-4** Nøglerne og rækkefølgen af svarmulighederne er uændrede. Import med de gamle etiketter understøttes ikke:
  løsningen er ikke i produktion, så der er ingen ældre importfiler at tage hensyn til.
- **FR-6** Beskrivelsen øverst i hvert trin (afsnittenes `description`) skrives også i hverdagssprog. Den er
  redaktionel og ændrer ikke regelversionen.
- **FR-5** Omskrivningen må ikke ændre spørgsmålenes betydning. Klassifikationen skal være materielt uændret.

## Afgrænsning
- Kun spørgeskemaet (`questionnaire.yaml`). Fasttrack-spørgsmålene var allerede i hverdagssprog. Dokumentskabeloner
  (DPIA, FRIA, TIA m.fl.) udfyldes med Legal/DPO og er ikke omfattet.
- Rækkefølgen og nøglerne er uændrede, så nummervalg og eksisterende svar virker som før.

## Golden master og regelversion
Spørgsmålstekster er normative (specs/013), så regelversionen ændres fra `b5a5460ccc33` til `df9110341bdc`.
1110 af 3012 fingeraftryk ændres, fordi begrundelser og åbne punkter citerer spørgsmålsteksten. På de samme input er
0 tilfælde materielt ændret (status, DPIA, krav, issues og antal åbne punkter er ens).
