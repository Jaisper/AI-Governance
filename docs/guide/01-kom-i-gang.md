# Kom i gang

AI Control Tower er selskabets samlede overblik over AI-systemer. For hvert system registrerer du nogle
få oplysninger, og løsningen vurderer så – regelbaseret og med henvisning til lovgrundlaget – hvilke krav der
gælder efter **EU AI Act, DORA, GDPR** og pensions- og forsikringsreguleringen (Solvens II, EIOPA, IDD,
forsikringsaftaleloven, hvidvaskloven). Resultatet sendes automatisk videre til **ServiceNow**,
**Decision Focus** og **ARIS**.

## Forløbet i fire trin
1. **Registrering** – beskriv systemet: hvad det gør, hvilken teknologi og leverandør, hvem det påvirker,
   hvilke data det bruger, og hvordan det drives. Se [Registrering](03-registrering.md).
2. **Vurdering** – se risikoklasse, governance-niveau, de gældende krav og hvilke dokumenter der skal
   udarbejdes (fx DPIA og FRIA). Se [Vurderingen](04-vurdering.md).
3. **Integration** – send data til ServiceNow, Decision Focus og ARIS. Se [Integration](07-integration.md).
4. **Dossier** – det samlede dossier med revisionsspor. Se [Dossier](08-dossier.md).

Trinene vises øverst på hvert system. Du kan altid hoppe frem og tilbage; vurderingen opdateres for hvert svar.

## Sådan registrerer du dit første system
1. Klik **+ Registrér AI-system** øverst til højre, og vælg **Andet AI-system** (fuld registrering). Er det en
   agent, du selv har bygget i Copilot Studio, så vælg **Fasttrack** – se
   [Fasttrack for Copilot Studio-agenter](03-registrering.md).
2. Udfyld **Identifikation** (navn, beskrivelse, formål, ejer). Har systemet allerede et CI i ServiceNow,
   kan du søge det frem og hente kendte oplysninger.
3. Gå trinene igennem med **Næste →**. Er du i tvivl, så klik **Hvorfor spørger vi?** ved spørgsmålet, eller
   vælg "Ved ikke" – det registreres som et åbent punkt (se [Hvorfor "ved ikke" giver strengere krav](12-faq.md)).
4. Når alle påkrævede svar er givet, klik **Se vurdering →**.

Det tager typisk 10-20 minutter. Du kan også få hjælp af **✦ Assistent**, der stiller spørgsmålene i en
samtale og udfylder formularen for dig (kun i serverinstallationen).

## Hjælp, mens du arbejder
- **Hjælpetekst** under hvert felt forklarer, hvad der menes.
- **Hvorfor spørger vi?** viser formålet, lovhenvisningen og hvilke systemer svaret sendes til.
- **? Vejledning** på hver skærm åbner det relevante afsnit af denne vejledning, og de små **?** ved fx
  risikoklasse, governance-niveau, DPIA og dokumenter springer direkte til forklaringen.
- **Læs mere i vejledningen →** står under "Hvorfor spørger vi?" ved de spørgsmål, hvor vejledningen uddyber.
- **Spørg vejledningen** (i Brugervejledning) – skriv et spørgsmål med egne ord. Du får de relevante afsnit og,
  i serverinstallationen, et kort AI-svar med kildehenvisninger.
- **Teknisk dokumentation** (i menuen) er til IT-sikkerhed, udvikling og drift: løsningens opbygning, sikkerhed,
  brugen af Claude, udviklingsforløbet, test, drift og vedligehold. Den har samme indholdsfortegnelse og søgning.

## Hvad AI'en gør – og ikke gør
Klassifikationen og kravene beregnes **altid** af faste regler i vidensbasen, så samme svar giver samme
resultat. Assistenten og "Spørg vejledningen" hjælper med at indsamle og forklare – de træffer aldrig den
regulatoriske afgørelse.
