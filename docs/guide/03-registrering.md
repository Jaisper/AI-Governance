# Registrering af et AI-system

Registreringen er delt i seks trin. Venstre side viser trinene og hvor mange svar der mangler; højre side viser
**Regulatorisk billede**, som opdateres for hvert svar.

## Fasttrack for Copilot Studio-agenter
Har du selv bygget en agent i Microsoft Copilot Studio til intern brug i dit team eller din afdeling, kan du
vælge **Fasttrack** under **+ Registrér AI-system**. Det tager typisk 3-5 minutter:

1. **Om agenten** – navn, beskrivelse, formål, enhed, ejer og livscyklus.
2. **Stopspørgsmål** – otte spørgsmål med *ja*, *nej* eller *ved ikke*: bruges den af eksterne, indgår den i
   beslutninger om personer, bruges den i HR eller til at aflæse følelser, har den adgang til kundedata eller
   følsomme oplysninger, kan den handle på egen hånd, er en kritisk funktion afhængig af den, og bruges den
   af flere afdelinger?
3. **Udfyldt for platformen** – svar, der er ens for alle Copilot Studio-agenter (leverandør Microsoft, SaaS,
   generativ AI osv.). De er fastlagt af IT og Compliance og vises, så du kan se, hvad der antages.

**Nej til alle** stopspørgsmål: agenten registreres færdig. Fasttracket udfylder resten med forsigtige svar
(fx at agenten behandler medarbejderoplysninger og chatter med personer) og vurderes med **de samme regler**
som alle andre systemer – typisk *begrænset risiko* med krav om at oplyse brugerne om, at de taler med en AI.
Kravene skal stadig håndteres under **Vurdering**. Svarene står med kilden *Fasttrack* i dossieret.

Derfor står *Behandler systemet personoplysninger* til **Ja** i trin 4, selv om du har svaret nej til kunde- og
følsomme data: agenten behandler medarbejdernes egne spørgsmål, navn, bruger-id og loggede samtaler. Det er
platformens behandling og dækkes af platformens behandlingsaktivitet – du skal ikke gøre noget for den
enkelte agent. Hvert svar viser mærket **Fasttrack** og begrundelsen, og listen kan ses i fasttrack-formularen under
*Svarer du nej til alle stopspørgsmål …*.

**Ja eller ved ikke** til ét stopspørgsmål: agenten sendes videre til den fulde registrering med en
begrundelse. Dine svar og platformens svar er gemt, så du fortsætter, hvor du slap.

**Gentjek:** Ejeren gentjekker stopspørgsmålene hvert år (**Gentjek nu** på systemets side). Ændres et svar,
som fasttracket har udfyldt – fx anvendelsesområdet – bortfalder fasttracket, og systemet følger det normale
forløb. Svarer man *ja* ved et gentjek, skal fasttrackets svar gennemgås og bekræftes i registreringen igen.

**DPIA:** Platformen kræver en DPIA. Screeningen finder to EDPB-kriterier: ny teknologi (generativ AI) og
sårbare registrerede – EDPB nævner medarbejdere som sårbare på grund af det ulige magtforhold til arbejdsgiveren.
Sammen rammer de punkt 4 på Datatilsynets liste. Kravet dækkes af **platformens fælles DPIA** (GDPR art. 35(1),
2. pkt. tillader én konsekvensanalyse for ensartede behandlinger) – du skal ikke lave en DPIA for din agent.
Stopspørgsmålene sikrer, at agenten ligger inden for den behandling, platformens DPIA dækker.

**Billeder, video og lyd:** Kan agenten generere eller redigere billeder, video eller lyd af personer, skal den
gennem det normale forløb. Fra 2. december 2026 er det forbudt at generere intimt materiale af personer uden
samtykke og overgrebsmateriale (AI Act art. 5(1)(ba)/(bb)).

**Fortegnelse, informationsregister og AI-oplysning dækkes af platformen – ikke af din agent.** Agenten
behandler personoplysninger, så art. 30 gælder. Men det er platformens behandling, og den dækkes én gang:

- **Art. 30:** fortegnelsen føres pr. behandlingsaktivitet. Agenten kobles til platformens aktivitet
  (fx "Medarbejderes brug af Copilot") og får ikke sin egen linje.
- **DORA-informationsregistret og kontraktvilkårene** (art. 28(3) og 30(2)) føres pr. aftale. Agenten bruger den
  eksisterende Microsoft-aftale.
- **Oplysning om AI (AI Act art. 50(1)):** pligten er udbyderens (Microsoft). Virksomheden kontrollerer én gang for
  platformen, at agentskabelonen oplyser brugerne om, at de taler med en AI. Brug skabelonen, så er kravet dækket.
- **GDPR-krav til platformen:** oplysningstekst (art. 13-14), privacy by design (art. 25), behandlingssikkerhed
  (art. 32) og brudproces (art. 33-34) dokumenteres én gang for platformen.
- **TIA og leverandørvurdering (TPA):** overførslen til tredjelande og vurderingen af Microsoft som leverandør er
  lavet én gang for Microsoft-aftalen.
- **Databehandleraftale (GDPR art. 28):** Microsofts databehandleraftale gælder alle agenter.
- **DORA for platformen:** IKT-risikostyringsrammen, adgangsstyring og publiceringsregler, overvågning, backup,
  hændelsesproces og testprogram (art. 5-6, 9, 10, 12, 17-19 og 24) gælder Microsoft 365-tenanten, ikke den enkelte
  agent.
- **AI for virksomheden:** AI-politikken (Solvens II), AI-færdigheder (AI Act art. 4) og vurderingen af Microsofts
  dokumentation for sprogmodellerne sikres én gang.

**Det eneste krav, der er din agents eget,** er registreringen som IT-aktiv i CMDB (DORA art. 8). Agenten skal kunne
findes og kobles til den forretningsfunktion, den understøtter.

Referencerne angives af Compliance/DPO i `config/settings.yaml` (`fasttrack.copilot_studio`). Er de angivet,
står kravene som implementeret med henvisning (**Dækket af platformen**). Mangler de, står kravene som
**Afventer platformen** – du skal ikke selv oprette noget. Bortfalder fasttracket, gælder dækningen ikke
længere, og kravene åbnes igen.

Udvides fasttrack-profilen senere med nye faste svar (fx når der kommer et nyt spørgsmål), får eksisterende
fasttrack-agenter dem automatisk ved næste genberegning. Det står i revisionssporet som *fasttrack.migrated*.

## Trinene
| Trin | Hvad du beskriver | Bruges især til |
|---|---|---|
| **Identifikation** | Navn, beskrivelse, formål, forretningsenhed, systemejer, livscyklus, faktisk ibrugtagningsdato (ikke en planlagt), om en pilot er reel anvendelse, væsentlige ændringer | Inventar, ServiceNow CI, overgangsreglen (art. 111(2)) |
| **Teknologi og leverandør** | Teknikker (ML, generativ AI, regler…), egenudviklet/købt/SaaS, leverandør, tilpasning, GPAI-model, hosting | AI-definitionen (art. 3), udbyder/idriftsætter, DORA tredjepart |
| **Anvendelse og påvirkning** | Forbudt praksis, anvendelsestilfælde (tegning, skade/TAE, rådgivning, aktuar…), forsikringsklasser, arvelige egenskaber, beslutningsrolle, retsvirkning, profilering, art. 6(3)-undtagelse, interaktion med personer, genereret indhold | Risikoklasse (bilag III), art. 22, art. 50, sektorkrav |
| **Data og personoplysninger** | Personoplysninger, særlige kategorier (fx helbred) og strafbare forhold med hjemmel (art. 9(2) og databeskyttelsesloven § 8), registrerede og antal, sammenkøring, træningsdata, reference til art. 30-fortegnelsen | GDPR, DPIA-screening, art. 30 |
| **Drift og kritikalitet** | ServiceNow-CI, forretningsservice (det overordnede niveau i CMDB'en), kritisk/vigtig funktion, IKT-kontrakt, overvågning | DORA, ServiceNow |
| **Proces og kontrol** | ARIS-processer (de konkrete procestrin under forretningsservicen), menneskeligt tilsyn, nødprocedure | Kontrolpunkter i ARIS, AI Act art. 14 og 26 |

## Hjælpetekster og "Hvorfor spørger vi?"
Spørgsmålene er skrevet til dig i forretningen – du skal ikke kunne lovgivningen for at svare. Lovhenvisningerne
står under **Hvorfor spørger vi?**, og fagudtryk forklares i hjælpeteksten. Er du i tvivl, så svar »Ved ikke« og
spørg Legal eller DPO – det behandles forsigtigt.

Under hvert felt står en kort hjælpetekst. **Hvorfor spørger vi?** folder formål og lovhenvisning ud og viser,
hvilke reguleringer svaret påvirker, og hvilke målsystemer det sendes til. Ved valgmuligheder står en kort
forklaring under hvert valg.

## "Ved ikke"
Ved du ikke svaret, så vælg "Ved ikke" frem for at gætte. Løsningen er **konservativ**: et ubesvaret
spørgsmål tolkes til den strengeste rimelige konsekvens og vises som **åbent punkt** i vurderingen, indtil det er afklaret.
Eksempler: er det ikke besvaret, om systemet behandler personoplysninger, antages det; er det uklart, om der
træffes automatiske afgørelser, antages GDPR art. 22; og er forbudte praksisser eller anvendelsesområder ikke
besvaret, er risikoklassen **ikke fastlagt**.

Antagelser vises med mærket **antaget** i *Regulatorisk billede* og i vurderingen – de er ikke svar, og intet
er udfyldt for dig. Mens registreringen ikke er færdig, er DPIA og dokumenter **foreløbige**: du bliver bedt om
at besvare spørgsmålene, ikke om at oprette dokumenter, der måske slet ikke er nødvendige.

## Hent data fra ServiceNow
I Identifikation kan du søge på navn eller `sys_id` og hente kendte oplysninger fra CMDB. Hentede svar er
markeret med kilden og er **ubekræftede**, indtil du har bekræftet dem – ubekræftede svar tæller som manglende.

## Assistenten
**✦ Assistent** åbner en samtale med Claude, der stiller de relevante spørgsmål, slår op i ServiceNow/ARIS og
udfylder formularen. Du kan skrive i formularen og samtalen på skift. Assistenten er kun tilgængelig i
serverinstallationen (se [Demo eller serverinstallation](11-demo-server.md)).

Samtalen er din egen. Kolleger, der åbner assistenten på samme system, får hver deres samtale. Svar, du selv giver
i samtalen, gemmes som dine svar. Værdier, som assistenten foreslår eller henter fra ServiceNow/ARIS, er
**ubekræftede**, og **kun du kan bekræfte dem** med **Bekræft** ved spørgsmålet. Assistenten kan ikke selv
bekræfte noget.

## Hvornår er registreringen færdig?
Når alle påkrævede svar er givet og bekræftet. Indtil da er vurderingen **foreløbig**, og der vises et
banner. Du kan sagtens se den foreløbige vurdering undervejs.
