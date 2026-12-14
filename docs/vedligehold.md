# Vedligehold af vidensbasen

Vidensbasen ejes af Compliance. Ændringer sker via pull request med review fra Compliance og grøn CI.

## Nyt krav
Tilføj under `requirements:` i relevant fil i `knowledge/regulations/`:

```yaml
- id: AIA-ARTxx            # unikt på tværs af filer
  reference: Art. xx
  title: …
  summary: …
  applies_when: {fact: ai_act.risk_class, eq: high}   # kun fakta fra specs/…/data-model.md
  control: …
  evidence: [ … ]
  system_of_record: decision_focus   # servicenow | decision_focus | aris | governance_store
  source_type: binding_eu            # binding_eu | binding_dk | supervisory | supervisory_by_analogy | internal_policy | internal_interpretation
  verification: verified_primary     # verified_primary | unverified | pending_legal_review
  verified_on: "2026-12-12"          # påkrævet ved verified_primary
  verification_note: …               # påkrævet ved verified_primary: hvad er kontrolleret, mod hvilken kilde
  applies_from: "2027-12-02"         # før datoen er kravet "fremtidigt"
  transitional: aia_111_2            # valgfri overgangsregel (knowledge/rules/classification.yaml)
  preparation: …                     # forberedende kontrol, mens kravet er fremtidigt
```

Fælles værdier kan stå under `defaults:` øverst i filen – men **ikke** verifikationsfelterne: hvert krav angiver
selv `verification` (specs/014 FR-2), så et nyt krav aldrig arver en verifikation, det ikke har fået. Nye krav
tilføjes som `unverified`, indtil Legal har kontrolleret dem mod primærkilden. Kildetypen skal være korrekt: intern politik og
tilsynspraksis må aldrig fremstå som lov (specs/011 FR-12). Ændres et kravs tekst, markeres systemer med status
sat mod den gamle tekst "skal genbekræftes".

**Regelversion og CHANGELOG (specs/013):** Regelversionen er et hash af vidensbasens normative indhold
(betingelser, ids, kildetyper, referencer, datoer, kontroller, evidens, spørgsmålenes og stopspørgsmålenes tekst
samt skabelonernes struktur og de svar, de henter ind). Hjælpetekster, titler, beskrivelser, vejledning og
formatering ændrer den ikke (`EDITORIAL_KEYS` i `knowledge.py`, specs/014 FR-7). Ændres versionen, skal en linje
tilføjes øverst i [`knowledge/CHANGELOG.md`](../knowledge/CHANGELOG.md) – det testes. Find den nye version med
`python -c "from ai_governance import knowledge; print(knowledge.rule_version())"`, og kør `aigov reassess` efter
udrulning.

Kør `python scripts/build_traceability.py` bagefter – `docs/traceability.md` skal være ajour (testes).

`tests/test_knowledge.py` fejler, hvis et krav refererer til ukendte fakta, eller et spørgsmål har en
betingelse på et senere spørgsmål.

## Nyt spørgsmål
Tilføj i `knowledge/intake/questionnaire.yaml`. Bruges det i klassifikationen, så opdatér
`classification.py`, `data-model.md` og tilføj test. Skal det til et målsystem, så tilføj det i
`data_ownership.yaml`.

Et nyt **påkrævet** spørgsmål ugyldiggør ikke trufne beslutninger og godkendelser med det samme (specs/014 FR-1):
kan et af de mulige svar genskabe grundlaget, gælder de *foreløbigt* med et åbent punkt, indtil spørgsmålet er
besvaret. Først et svar, der ændrer grundlaget, får dem til at bortfalde. Svaret skal være ja/nej eller et valg;
med mere end 32 kombinationer af ubesvarede spørgsmål bortfalder de som før. Gælder spørgsmålet også fasttrack, så
tilføj et fast svar i profilen (`platform_answers`/`pass_answers`) – eksisterende fasttrack-systemer får det ved
næste `aigov reassess` (`fasttrack.migrated` i audit-loggen).

## Genklassifikation efter ændringer
```bash
aigov reassess   # genberegner alle forældede systemer (specs/012)
```
En vurdering er forældet, når en genberegning med dagens dato og den aktuelle regelversion giver et andet
resultat (ændret vidensbase eller en indtrådt anvendelsesdato). Genberegningen logges som
`classification.reassessed`. Serveren kører den automatisk ved opstart; slå det fra med
`AIGOV_REASSESS_ON_START=0`. API: `POST /api/reassess` med `{"system_ids": [...]}` (valgfrit).
Kravstatus bevares; nye krav oprettes som `open`. Godkendte DPIA'er og dokumenter, hvis grundlag er ændret,
markeres *Skal genbekræftes* (`approval.needs_review`).

En godkendelse gemmer de værdier, den bygger på (`approved_values`, specs/016 FR-2). Tilføjes en ny reference til
en skabelon (en pladsholder, et `prefill`-spørgsmål eller en betingelse), bliver godkendte dokumenter kun forældede,
hvis den nye reference ændrer det forudfyldte indhold. Godkendelser fra før specs/016 (kun et hash) bevares, hvis
det godkendte indhold svarer til det, registreringen giver i dag. Afprøv alligevel en skabelonændring mod en kopi
af produktionsdatabasen med `aigov reassess`, før den udrulles.

## Beslutninger, der kræver mennesker
Art. 6(3)-undtagelsen og den dataansvarliges DPIA-beslutning (art. 35(1)) træffes i appen af Legal/Compliance og
den dataansvarlige – aldrig via svar. Beslutningen bindes til sit grundlag og bortfalder, hvis svarene ændres.
DPO'en rådgiver, men godkender ikke DPIA'en, og DPO'en skal angives ved DPIA-beslutningen. Konfigurér
virksomhedens DPO'er i `roles.dpo` i `config/settings.yaml` (login → navn, specs/014 FR-4): så vælges DPO'en fra en
liste, login gemmes på beslutningen, og en DPO kan ikke træffe eller godkende beslutningen – uanset om der logges
ind med login eller navn. Uden `roles.dpo` er feltet fritekst. Begrundelser og DPO-rådgivning skal være på mindst
20 tegn og må ikke være pladsholdere; en EU-databasereference skal indeholde et nummer (FR-8).
Overgangsreglen i art. 111(2) påberåbes ud fra svarene, men skal bekræftes eller afvises af Legal (beslutningen
`art111_2`); først en bekræftelse gør højrisikokravene til "kommende". En overførsel efter en undtagelse i GDPR art.
49 kræver Legals beslutning `gdpr_art49` (specs/016 FR-4).

## Periodisk review
- Kvartalsvis: `timeline.yaml` (punkter med `verify: true`), nye retningslinjer fra Kommissionen, EBA, ESMA,
  EIOPA og Finanstilsynet.
- Krav med `verification: unverified` eller `pending_legal_review` (se `docs/traceability.md`) gennemgås af Legal.

## Drift med flere processer
Databasen kan deles af flere processer (fx flere web-workers og `aigov reassess`). Hver skrivning sker i én
`BEGIN IMMEDIATE`-transaktion, så audit-loggens hash-kæde forbliver lineær (specs/014 FR-3). Gemmer to brugere samme
system samtidig, afvises den sidste med "…er ændret af en anden – genindlæs og prøv igen". Tjek kæden med
`aigov audit --verify`.

