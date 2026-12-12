# Registrering af et AI-system

Registreringen er delt i seks trin. Venstre side viser trinene og hvor mange svar der mangler; højre side viser
**Regulatorisk billede**, som opdateres for hvert svar.

## Trinene
| Trin | Hvad du beskriver | Bruges især til |
|---|---|---|
| **Identifikation** | Navn, beskrivelse, formål, forretningsenhed, systemejer, livscyklus | Inventar, ServiceNow CI |
| **Teknologi og leverandør** | Teknikker (ML, generativ AI, regler…), egenudviklet/købt/SaaS, leverandør, tilpasning, GPAI-model, hosting | AI-definitionen (art. 3), udbyder/idriftsætter, DORA tredjepart |
| **Anvendelse og påvirkning** | Forbudt praksis, anvendelsestilfælde (tegning, skade/TAE, rådgivning, aktuar…), forsikringsklasser, arvelige egenskaber, beslutningsrolle, retsvirkning, profilering, art. 6(3)-undtagelse, interaktion med personer, genereret indhold | Risikoklasse (bilag III), art. 22, art. 50, sektorkrav |
| **Data og personoplysninger** | Personoplysninger, særlige kategorier (fx helbred), registrerede og antal, sammenkøring, træningsdata, reference til art. 30-fortegnelsen | GDPR, DPIA-screening, art. 30 |
| **Drift og kritikalitet** | ServiceNow-CI, forretningsservice, kritisk/vigtig funktion, IKT-kontrakt, overvågning | DORA, ServiceNow |
| **Proces og kontrol** | ARIS-processer, menneskeligt tilsyn, nødprocedure | Kontrolpunkter i ARIS, AI Act art. 14 og 26 |

## Hjælpetekster og "Hvorfor spørger vi?"
Under hvert felt står en kort hjælpetekst. **Hvorfor spørger vi?** folder formål og lovhenvisning ud og viser,
hvilke reguleringer svaret påvirker, og hvilke målsystemer det sendes til. Ved valgmuligheder står en kort
forklaring under hvert valg.

## "Ved ikke"
Ved du ikke svaret, så vælg "Ved ikke" frem for at gætte. Løsningen er **konservativ**: et ubesvaret
spørgsmål tolkes til den strengeste rimelige konsekvens og vises som **åbent punkt** i vurderingen, indtil det er afklaret.
Eksempler: er det ikke besvaret, om systemet behandler personoplysninger, antages det; er det uklart, om der
træffes automatiske afgørelser, antages GDPR art. 22; og er forbudte praksisser eller anvendelsesområder ikke
besvaret, er risikoklassen **ikke fastlagt**.

## Hent data fra ServiceNow
I Identifikation kan du søge på navn eller `sys_id` og hente kendte oplysninger fra CMDB. Hentede svar er
markeret med kilden og er **ubekræftede**, indtil du har bekræftet dem – ubekræftede svar tæller som manglende.

## Assistenten
**✦ Assistent** åbner en samtale med Claude, der stiller de relevante spørgsmål, slår op i ServiceNow/ARIS og
udfylder formularen. Du kan skrive i formularen og samtalen på skift. Assistenten er kun tilgængelig i
serverinstallationen (se [Demo eller serverinstallation](11-demo-server.md)).

## Hvornår er registreringen færdig?
Når alle påkrævede svar er givet og bekræftet. Indtil da er vurderingen **foreløbig**, og der vises et
banner. Du kan sagtens se den foreløbige vurdering undervejs.
