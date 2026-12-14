# Spørgsmål og svar

## Hvorfor giver "ved ikke" strengere krav?
Løsningen må aldrig give falsk grønt lys. Et ubesvaret spørgsmål tolkes derfor til den strengeste rimelige
konsekvens og vises som åbent punkt. Når du afklarer svaret, genberegnes vurderingen.

## Hvorfor er mit system højrisiko?
Se begrundelsen under **Risikoprofil** på vurderingen. Typisk skyldes det, at systemet bruges til
risikovurdering og prisfastsættelse ved liv- eller sundhedsforsikring (bilag III, pkt. 5 c), eller til
HR. Hvis systemet kun udfører en snæver, forberedende opgave, kan art. 6(3)-undtagelsen være relevant – den
skal dokumenteres og godkendes af Legal/Compliance, og indtil da behandles systemet som højrisiko. Den kan ikke
bruges ved tegning af liv- og sundhedsforsikring eller i HR, fordi vurderingen af personen i sig selv er
profilering, og har I købt systemet, kræver den leverandørens dokumentation og registrering i EU-databasen.

## Hvornår gælder højrisikokravene?
Fra 2. december 2027 for bilag III-systemer (art. 113, som ændret af forordning (EU) 2026/1744). Indtil da står
kravene som **Gælder fra 2027-12-02** med en forberedende kontrol. Er systemet taget i brug før den dato, gælder
kravene kun, hvis designet ændres væsentligt (art. 111(2)) – det markeres som **Overgangsregel**. AI-færdigheder
(art. 4) og forbuddene (art. 5) gælder allerede.

## Hvad betyder "Afventer juridisk vurdering"?
At et punkt ikke kan afgøres af regler alene – fx en art. 6(3)-undtagelse, der er gjort gældende, en DPIA-beslutning,
den dataansvarlige skal træffe, eller en mulig forbudt praksis. Vurderingen er foreløbig, indtil Legal, DPO eller
den dataansvarlige har taget stilling. Se [Vurderingen](04-vurdering.md).

## Hvad betyder "Modstridende svar"?
At to svar ikke kan være sande samtidig – fx nej til personoplysninger, men ja til helbredsoplysninger. Løsningen
lægger den forsigtige tolkning til grund, men godkendelser, beslutninger og synkronisering er blokeret, til
svarene er rettet.

## Er vurderingen en juridisk godkendelse?
Nej. Løsningen er et beslutningsstøtteværktøj. Hvert krav viser, om det bygger på EU-ret, dansk ret,
tilsynspraksis eller intern politik, og om hjemlen er kontrolleret. Konklusionerne er foreløbige, indtil Legal
og DPO har bekræftet dem.

## Hvornår skal jeg lave en DPIA?
Altid, når loven kræver det (art. 35(3)) eller behandlingen står på Datatilsynets liste. To eller flere af
EDPB's kriterier betyder, at en DPIA formodes påkrævet. Ellers træffer den dataansvarlige en dokumenteret
beslutning efter DPO'ens rådgivning. Husk, at medarbejdere og børn tæller som sårbare registrerede. Se [DPIA](05-dpia.md).

## Hvorfor spørges der om børn?
Børn indgår i pension og forsikring som begunstigede, medforsikrede og i børneforsikringer. De er sårbare
registrerede efter EDPB's retningslinjer, og udbydere af højrisiko-AI skal i risikostyringen tage stilling til,
om systemet kan påvirke personer under 18 år negativt (AI Act art. 9(9)). "Ved ikke" behandles som ja.

## Hvad gør vi ved en hændelse med et AI-system?
Pligterne afhænger af rollen og systemet: AI Act art. 73 (udbyder) eller art. 26(5) (idriftsætter) ved alvorlige
hændelser med højrisiko-AI, altid DORA-klassifikation – og behandler systemet personoplysninger, også GDPR art.
33-34 (Datatilsynet inden 72 timer). Kortet **Ved en hændelse** på vurderingen viser pligter og frister for netop
dit system. Se [Vurderingen](04-vurdering.md) og [Integration](07-integration.md).

## Hvornår skal jeg lave en TIA eller en leverandørvurdering (TPA)?
En TIA kun, når personoplysninger overføres til eller kan tilgås fra et land uden for EU/EØS, og overførslen ikke
er dækket af en tilstrækkelighedsafgørelse (fx EU-US Data Privacy Framework). En TPA, når systemet bruger en
ekstern IKT- eller AI-leverandør. Løsningen udløser dem automatisk ud fra registreringen. Se
[Dokumenter](06-dokumenter.md).

## Hvornår skal jeg lave en FRIA?
Når systemet er højrisiko efter bilag III pkt. 5 c (risikovurdering og prisfastsættelse ved liv- og
sundhedsforsikring) og selskabet anvender det (idriftsætter). FRIA'en skal være lavet, før systemet tages i
brug. Se [Dokumenter](06-dokumenter.md).

## Hvordan får jeg art. 30-oplysningerne over i Excel?
Åbn dokumentet "Input til fortegnelsen" og brug **⧉ Kopiér linje** eller **⬇ CSV**. Alle linjer kan hentes
samlet. Se [Dokumenter](06-dokumenter.md).

## Er en chatbot på hjemmesiden højrisiko?
Normalt ikke. En kundechat er typisk **begrænset risiko** med gennemsigtighedspligt (art. 50, fra 2. august
2026): kunden skal vide, at de taler med AI. Pligten er udbyderens; har I købt chatten, kontrollerer I, at
oplysningen er der. Giver chatten pensionsrådgivning, gælder også IDD-krav (egnethedsvurdering dog kun for
forsikringsbaserede investeringsprodukter).

## Vi bruger en model fra en leverandør (fx en GPAI-model). Er vi så udbyder?
Normalt er selskabet **idriftsætter**. Ændrer I systemet væsentligt, ændrer formålet, så det bliver højrisiko,
eller markedsfører det under eget navn, kan I blive udbyder (art. 25). Svarer du "ved ikke" til, om I ændrer
systemet, behandles selskabet som udbyder, indtil det er afklaret. Rollen vises på vurderingen, og
udbyder- og idriftsætterkrav vises hver for sig.

## Hvad betyder governance-niveau 1, 2 og 3?
Hvor tæt systemet skal følges, og hvor ofte det gennemgås (12, 24 eller 36 måneder). Se [Vurderingen](04-vurdering.md).

## Hvad sker der, når jeg ændrer et svar?
Vurderingen genberegnes straks, ændringen logges i revisionssporet, og synkroniseringsstatus skifter til
"Ændret siden sidste sync", hvis data til målsystemerne er påvirket.

## Hvorfor står min vurdering som "Forældet"?
Vurderingen blev lavet med en ældre regelversion, en anvendelsesdato er indtrådt, eller en dato i svarene (fx en
planlagt ibrugtagning) er passeret siden. Klik **Genberegn**
på vurderingen. Indtil da kan systemet ikke synkroniseres. Se [Vurderingen](04-vurdering.md).

## Hvad sker der med en beslutning, når der kommer nye spørgsmål?
Den gælder foreløbigt, hvis et svar på det nye spørgsmål kan føre til samme grundlag – og et åbent punkt beder dig
besvare det. Først når dit svar ændrer grundlaget, bortfalder beslutningen. Se [Vurderingen](04-vurdering.md).

## Hvorfor skal en godkendt DPIA eller FRIA "genbekræftes"?
Fordi svarene, den byggede på, er ændret efter godkendelsen. Gennemgå dokumentet og godkend det igen. En ny
version af løsningen gør kun et dokument *Skal genbekræftes*, hvis det ændrer det forudfyldte indhold. Se
[DPIA](05-dpia.md) og [Dokumenter](06-dokumenter.md).

## Kan jeg slette et system?
Nej, men du kan arkivere det. Se [Slet/arkivér og gendan](09-arkivering.md).

## Kan jeg stole på AI-svarene?
AI-svar i vejledningen bygger kun på vejledningens tekst og henviser til kilden – læs afsnittet, hvis svaret er
vigtigt. Den regulatoriske vurdering laves aldrig af AI, men af faste regler.

## Kan jeg bruge AI Control Tower på mobilen?
Ja. Siderne tilpasser sig skærmen: tabeller vises som kort, og menuen (Inventar, Kravbibliotek,
Brugervejledning) ligger under logoet. Registrering af et nyt system er lettest på en computer, men opslag,
status og godkendelser fungerer fint på telefon og tablet.

## Skal jeg registrere en agent, jeg selv har bygget i Copilot Studio?
Ja – alle AI-systemer skal i inventaret. Brug **Fasttrack** under **+ Registrér AI-system**; det tager få
minutter for en intern agent. Se [Fasttrack for Copilot Studio-agenter](03-registrering.md).
