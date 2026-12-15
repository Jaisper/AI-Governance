# Vurderingen

Vurderingen viser, hvad registreringen betyder regulatorisk. Den beregnes af faste regler i vidensbasen; hver
konklusion har en **begrundelse og en henvisning** til artikel eller bestemmelse.

## Risikoklasse efter EU AI Act
- **Forbudt** (art. 5) – systemet må ikke anvendes. Eskalér straks til AI-komité/direktion.
- **Højrisiko** (art. 6 og bilag III) – fx risikovurdering og prisfastsættelse ved liv- og sundhedsforsikring
  (bilag III, pkt. 5 c). Fulde krav til risikostyring, data, logning, menneskeligt tilsyn og FRIA.
- **Begrænset risiko** (art. 50) – gennemsigtighedspligt, fx chatbots og AI-genereret indhold.
- **Minimal risiko** – kun krav om AI-færdigheder (art. 4).
- **Ikke AI** – uden for AI Act, men stadig et IKT-aktiv efter DORA.
- **Ikke fastlagt** – forbudte praksisser eller anvendelsesområder er ikke besvaret. Indtil de er besvaret,
  gælder governance-niveau 1, og systemet kan ikke synkroniseres.

Løsningen krydstjekker anvendelsen mod forbuddene: fx er følelsesgenkendelse over for medarbejdere eller
jobkandidater forbudt (art. 5(1)(f)), også selv om forbuddet ikke er krydset af – medmindre det udelukkende sker
af medicinske eller sikkerhedsmæssige grunde.

Fra 2. december 2026 er det også forbudt at bringe systemer i omsætning eller bruge dem til at generere intimt
materiale af identificerbare personer uden samtykke og materiale med seksuelt misbrug af børn (art. 5(1)(ba)/(bb)).
Kan systemet generere realistiske billeder, video eller lyd af personer, og er formålet eller foranstaltningerne
ikke afklaret, vises systemet som **mulig forbudt praksis**, indtil Legal har vurderet det.

Hvis systemet er omfattet af bilag III men opfylder en undtagelse i art. 6(3), skal undtagelsen dokumenteres
(se [Dokumenter](06-dokumenter.md)) og **godkendes af Legal/Compliance** (knappen **Træf beslutning**). Indtil
da behandles systemet som højrisiko. Godkendelsen bortfalder, hvis de svar, den bygger på, ændres. Begrænsninger:
- Risikovurdering og prisfastsættelse ved liv- og sundhedsforsikring (bilag III pkt. 5 c) og HR (4 a/4 b) er i
  sig selv **profilering**, så undtagelsen kan ikke bruges – heller ikke hvis der er svaret "ingen profilering".
- Kan output påvirke beslutningens udfald væsentligt, eller er det uafklaret, kan undtagelsen ikke bruges.
- Undtagelsen er **udbyderens** vurdering. Har I købt systemet, kræver den leverandørens dokumenterede
  vurdering (art. 6(4)) og registrering i EU-databasen. Er I selv udbyder, skal I registrere systemet (art. 49(2)).
  Det er uafklaret, hvornår registreringen kan ske, fordi højrisikoreglerne først gælder fra 2. december 2027.
  Legal kan derfor godkende undtagelsen uden referencen. Så står et åbent punkt, indtil referencen er registreret
  på beslutningen.

## Vurderingens status
Øverst ses vurderingens status, datoen og regelversionen:
- **Fuldstændig** – alle afgørende svar er givet.
- **Afventer svar** – vurderingen bygger på forsigtige antagelser.
- **Afventer juridisk vurdering** – et punkt skal vurderes af Legal/Compliance eller DPO.
- **Modstridende svar** – svarene modsiger hinanden. Løsningen lægger den forsigtige tolkning til grund, men
  godkendelser og synkronisering er blokeret, indtil svarene er rettet.

Vurderingen er beslutningsstøtte. Den er ikke en juridisk godkendelse.

### Forældet vurdering
En vurdering gemmes med den dato og regelversion, den blev lavet med. Ændres vidensbasen, eller indtræder en
anvendelsesdato (fx 2. december 2027), kan resultatet være et andet i dag. Så vises et gult banner
**Vurderingen er forældet** med årsagen, og systemet markeres **Forældet** på inventaret. Klik **Genberegn**
for at opdatere vurderingen; genberegningen logges som *classification.reassessed* med gammel og ny regelversion.
Serveren genberegner også forældede systemer ved opstart, og driften kan køre `aigov reassess`.
Synkronisering er blokeret, så længe vurderingen er forældet. Årsagen er så konkret som muligt – fx at en dato i
svarene (som en planlagt ibrugtagning) er passeret, eller at status ændres ved genberegningen.

### Nye spørgsmål og trufne beslutninger
Kommer der et nyt påkrævet spørgsmål til, bortfalder trufne beslutninger og godkendte dokumenter ikke straks. Kan
svaret på det nye spørgsmål stadig føre til samme grundlag, gælder beslutningen **foreløbigt**, og et åbent punkt
beder dig besvare spørgsmålet. Ændrer dit svar grundlaget, bortfalder beslutningen og skal træffes igen.

## Governance-niveau
| Niveau | Hvornår | Gennemgang |
|---|---|---|
| **1** | Højrisiko/forbudt/ikke fastlagt, eller understøtter en kritisk/vigtig funktion (DORA) | hver 12. måned |
| **2** | Begrænset risiko, DPIA påkrævet, beslutningsmodel, eller tredjepart med personoplysninger | hver 24. måned |
| **3** | Øvrige | hver 36. måned |

## Regulatorisk billede og krav
Kravene er grupperet efter område: **EU AI Act**, **DORA**, **GDPR** og **Sektor** (Solvens II, EIOPA, IDD,
FAL, hvidvask). For hvert krav ses reference, kontrol, forventet evidens og hvilket system der ejer opfølgningen.
Sæt status: **Åben**, **I gang**, **Implementeret** eller **Ikke relevant**. Nogle krav sættes automatisk til
Implementeret, når det tilhørende dokument er godkendt.

Hvert krav viser også:
- **Kildetype** – EU-ret, dansk ret, tilsynspraksis (evt. analogt) eller intern politik. Intern politik er ikke lov.
- **Gælder fra** – højrisikokravene gælder fx først fra 2. december 2027 (art. 113). Indtil da står kravet som
  fremtidigt med en forberedende kontrol. **Overgangsregel**: et system taget i brug før datoen er kun omfattet,
  hvis designet ændres væsentligt (art. 111(2)). Se nedenfor.
- **Ikke verificeret / Afventer Legal** – kravets hjemmel er ikke kontrolleret mod primærkilden, eller fortolkningen
  skal vurderes af Legal.
- **Skal genbekræftes** – kravets tekst er ændret, siden status blev sat.

## Sådan implementeres krav
AI Governance er stedet, hvor kravstatus vedligeholdes. Status sendes videre til Decision Focus ved
synkronisering; selve arbejdet udføres der, hvor kravet hører hjemme.

**Overblik pr. system.** Øverst i kravlisten står et kort for hvert system – Decision Focus, ServiceNow, ARIS og
AI Governance – med antal åbne og igangværende krav, der gælder nu, og hvem der typisk løser dem. Klik på et kort
for kun at se de krav, der ejes dér. **⬇ Åbne krav i hele inventaret (CSV)** giver en liste over alle åbne og
igangværende krav på tværs af AI-systemerne – fx til at fordele opgaver eller følge op i et ugemøde.

**Vejledning pr. krav.** Under hvert krav kan **Sådan implementeres kravet i …** foldes ud. Den viser:
- hvor kravet løses (fx som kontrol i Decision Focus eller som sag i ServiceNow),
- hvem der typisk gør det,
- trinene, og om kravet opfyldes automatisk, når et dokument godkendes her (fx DPIA eller fortegnelse),
- hvilken henvisning der skal angives som evidens.

**Implementeret kræver evidens.** Når status sættes til **Implementeret**, beder dialogen om en henvisning til,
hvor evidensen ligger – fx kontrol-id i Decision Focus, sagsnummer i ServiceNow, model-id i ARIS eller et
dokument-id her. Uden henvisning kan status ikke gemmes. Godkendes et dokument her, sættes kravet automatisk til
Implementeret med dokumentets id som henvisning.

**Ikke relevant kræver en begrundelse.** Skriv kort, hvorfor kravet ikke gælder for systemet. Begrundelsen
gemmes i revisionssporet og sendes med til Decision Focus, så 2. linje kan efterprøve den.

Henvisning og begrundelse vises under kravet og bevares, når vurderingen genberegnes.

## Overførsel efter art. 49
Bygger en overførsel til et tredjeland på en undtagelse i GDPR art. 49 (fx samtykke), vises kortet **Overførsel efter
en undtagelse**. Undtagelserne kan kun bruges lejlighedsvis, så Legal træffer en beslutning med begrundelse
(**Træf beslutning**). Beslutningen bindes til placering, leverandør, formål og følsomme oplysninger og bortfalder,
hvis de ændres. Afviser Legal, må overførslen ikke ske, og vurderingen afventer juridisk vurdering.

## Overgangsreglen (art. 111(2))
Overgangsreglen kan kun påberåbes for højrisikosystemer, der **faktisk er taget i brug** før 2. december 2027:
- Ibrugtagningsdatoen skal ligge før skæringsdatoen og må ikke ligge i fremtiden – en planlagt dato tæller ikke.
- Et pilotsystem tæller kun, hvis piloten er reel anvendelse over for kunder eller medarbejdere (ikke en test).
- Der må ikke være sket en væsentlig ændring af designet efter skæringsdatoen.

Er betingelserne opfyldt, er reglen kun **påberåbt**. Kortet **Overgangsregel (art. 111(2))** viser "Afventer
Legal", og vurderingen står som *Afventer juridisk vurdering*. Legal registrerer **Bekræft** eller **Afvis** med
begrundelse. Først en bekræftelse gør højrisikokravene til "kommende" for systemet. Ændres grundlaget (fx datoen
eller pilotstatus), bortfalder beslutningen og skal træffes igen.

## Åbne punkter
Åbne punkter er spørgsmål, der skal afklares – typisk "ved ikke"-svar eller forhold, der kræver juridisk
vurdering (fx forsikringsaftalelovens § 3 a om arvelige egenskaber). Afklar dem i registreringen. Punkter, der
starter med **Opfølgning**, er praktiske skridt, der ikke holder vurderingen i "Afventer juridisk vurdering" – fx
registreringen i EU-databasen (art. 49(2)), der registreres som reference på art. 6(3)-beslutningen.

## Ved en hændelse
Kortet viser, hvad der skal ske, hvis systemet er involveret i en hændelse: et spor for AI Act, DORA og – hvis
systemet behandler personoplysninger – GDPR. For hvert spor står pligterne, fristerne (fx "senest 72 timer") og
betingelserne. Kortet står også i dossieret.

## Krav til begrundelser
Begrundelser for beslutninger, DPO'ens rådgivning og begrundelser pr. kriterium skal kunne stå alene i
dokumentationen: mindst 20 tegn og ikke en pladsholder som "x", "TODO" eller "OK". En reference (fx fra
EU-databasen) skal indeholde det faktiske nummer – lad feltet stå tomt, indtil den foreligger.

## Relevante frister
Viser de datoer fra AI Act-tidslinjen, der er relevante for systemet. Digital Omnibus on AI (forordning (EU)
2026/1744) har udskudt højrisikokravene i bilag III til 2. december 2027. Datoerne er kontrolleret mod den
konsoliderede tekst; punkter, der ikke er, er markeret "verificér". Governance-niveau er intern politik – ikke et
lovkrav.

## DPIA og dokumenter
Kortet **Konsekvensanalyse (DPIA)** viser screeningen (se [DPIA](05-dpia.md)), og **Dokumenter, der skal
udarbejdes** viser de dokumenter, som svarene udløser (se [Dokumenter](06-dokumenter.md)).
