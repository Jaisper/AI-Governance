# Feature 008 – Samlet brugervejledning med AI-understøttelse

**Status**: Implementeret · **Dato**: 2026-12-09

## Baggrund
Brugerne (forretningsejere, Compliance, DPO, IT-risiko, governance-teamet) har i dag hjælpetekster på de enkelte
felter, men ingen samlet vejledning, der forklarer forløbet fra registrering til dossier, rollerne og
dokumenterne. Ønsket: "Lav en samlet user guide. Nem at navigere i … AI-understøttet."

## Brugerhistorier
1. Som ny bruger vil jeg åbne **Brugervejledning** fra topmenuen og se en indholdsfortegnelse, så jeg kan
   finde det afsnit, jeg har brug for.
2. Som bruger vil jeg **søge** i vejledningen og få de mest relevante afsnit med uddrag.
3. Som bruger vil jeg **stille et spørgsmål med egne ord** ("Hvornår skal jeg lave en FRIA?") og få et kort
   svar, der henviser til de afsnit, svaret bygger på.
4. Som bruger vil jeg fra hver skærm (registrering, vurdering, DPIA, dokumenter, integration, dossier) kunne
   åbne det afsnit af vejledningen, der handler om skærmen.
5. Som vedligeholder vil jeg skrive vejledningen som almindelig markdown i repoet, så den også kan læses på GitHub.

## Funktionelle krav
- FR-1 Vejledningen ligger som `docs/guide/NN-<id>.md`; første linje er `# Titel`; `##`-overskrifter er underafsnit.
- FR-2 `GET /api/guide` returnerer afsnit (id, titel, markdown, underafsnit) i rækkefølge.
- FR-3 `POST /api/guide/ask {question}` returnerer altid søgeresultater (afsnit + underafsnit, uddrag, score)
  fundet med deterministisk nøgleordssøgning (dansk normalisering, ingen netværk).
- FR-4 Hvis Claude er konfigureret (serverinstallation), indeholder svaret desuden `answer` (dansk, kort) og
  `sources` (afsnits-id'er). Claude får **kun** vejledningens tekst som grundlag og skal sige det, hvis svaret
  ikke står i vejledningen. Uden Claude (fx demoen) returneres `ai: {available: false, reason}` – søgningen virker stadig.
- FR-5 Webfladen har siden `#/guide[/<afsnit>]` med indholdsfortegnelse, søgefelt, "Spørg vejledningen" og
  links fra skærmene ("?" Vejledning) til det relevante afsnit.
- FR-6 Demoen (GitHub Pages) indeholder vejledningen.

## Ikke-funktionelle krav / constitution
- Princip I: Svar fra vejledningen er forklaringer – de ændrer aldrig klassifikation eller data, og svaret
  markeres "AI-genereret – tjek kilden".
- Princip VII: Spørgsmålet sendes til Claude uden systemdata eller personoplysninger (kun spørgsmål + vejledning).
- Markdown renderes sikkert (escapes; ingen rå HTML).
