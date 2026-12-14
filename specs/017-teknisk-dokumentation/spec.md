# 017 – Teknisk dokumentation til IT-sikkerhed og udviklingsorganisationen

**Status**: Implementeret · **Dato**: 2026-12-14

## Baggrund
IT-sikkerhed og udviklingsorganisationen skal kunne vurdere løsningen, før den tages i produktion, og kunne
overtage vedligeholdelsen. Brugervejledningen (`docs/guide/`) henvender sig til brugerne. Den tekniske
viden ligger spredt i specs, kode, tests og commit-historik.

## Brugerhistorier
- **US1:** Som IT-sikkerhed vil jeg have en samlet sikkerhedsbeskrivelse (trusselsbillede, adgang,
  dataflow, hemmeligheder, revisionsspor, kendte svagheder), så jeg kan godkende eller stille krav.
- **US2:** Som udviklingsorganisation vil jeg kunne følge hele udviklingsforløbet i detaljer – hvad der er
  bygget, i hvilken rækkefølge, hvorfor, og hvordan det er kvalitetssikret.
- **US3:** Som udviklingsorganisation vil jeg vide, hvordan Claude er brugt – både i løsningen og til at
  udvikle den – og hvilke kontroller der har været omkring det.
- **US4:** Som vedligeholder vil jeg have en beskrivelse af, hvordan løsningen vedligeholdes fremadrettet
  (vidensbase, kode, afhængigheder, drift, roller, kadence).

## Krav
- **FR-1:** Dokumentationen ligger i `docs/teknisk/` på dansk med en indgang (`README.md`) pr. målgruppe.
- **FR-2:** Indhold: løsningsbeskrivelse, sikkerhed, Claude i løsningen, udviklingsforløb, udviklingsproces
  og Claude Code, test og kvalitet, GitHub og CI/CD, drift, vedligehold, kendte begrænsninger.
- **FR-3:** Kun fakta, der kan efterprøves i repoet (kode, tests, specs, git-historik). Svagheder beskrives
  ærligt.
- **FR-4:** Ingen personoplysninger, prompts fra udviklingssessionerne eller interne review-rapporter i repoet
  (repoet er offentligt). Rapporterne omtales kun.
- **FR-5:** Ingen ændring af vidensbase eller regelversion.
- **FR-6:** Dokumentationen vises i appen som brugervejledningen: menupunktet **Teknisk dokumentation**
  (`#/teknisk`) med indholdsfortegnelse, kapitler, søgning og links mellem kapitler, men uden AI-svar. Den
  virker også i demoen. API: `GET /api/tech-docs`, `POST /api/tech-docs/search` (også i `_ROUTES`).

## Succeskriterier
- `pytest` er grøn, og regelversionen er uændret.
- Siden virker i browseren (desktop og mobil) uden konsolfejl, også i Pages-demoen.
- Alle relative links i `docs/teknisk/` peger på eksisterende filer.
