# DPIA – konsekvensanalyse

En konsekvensanalyse vedrørende databeskyttelse (DPIA, GDPR art. 35) er påkrævet, når behandlingen
sandsynligvis indebærer en høj risiko for de registreredes rettigheder.

## Screeningen
Screeningen har fire lag, og hvert lag vises for sig:

Flere lag afhænger af, om systemet **profilerer** (GDPR art. 4(4): automatisk vurdering af fx helbred, økonomi,
adfærd eller pålidelighed). Nogle anvendelser er altid profilering: **tegning** (risikovurdering og
prisfastsættelse), **svindelopdagelse** og **hvidvaskovervågning**. Her tilsidesættes svaret "ingen profilering",
og det står som et åbent punkt. **Markedsføring, skadesbehandling og HR** indebærer typisk profilering. Er
spørgsmålet ikke besvaret, antages profilering. Svarer du nej, respekteres svaret, men der står et åbent punkt,
så svaret kan kontrolleres.

1. **Loven (art. 35(3))** – systematisk og omfattende vurdering med betydelige virkninger, følsomme oplysninger i
   stort omfang, eller systematisk overvågning af offentligt tilgængelige områder i stort omfang. Så er en DPIA
   **påkrævet**.
2. **Datatilsynets liste (art. 35(4))** – fx ny teknologi eller lokationsdata sammen med ét andet kriterium. Så er
   en DPIA også **påkrævet**.
3. **EDPB's ni kriterier (WP248)** – fx evaluering eller scoring, følsomme oplysninger, stort omfang,
   sammenkøring, **sårbare registrerede** (syge, personer med nedsat erhvervsevne, **børn under 18 år** og
   **medarbejdere** på grund af det ulige magtforhold) og **ny teknologi** (fx generativ AI; en model, der har været brugt længe til samme
   formål, tæller ikke automatisk). To eller flere kriterier betyder, at en DPIA **formodes påkrævet**. Ét
   kriterium betyder, at det **kræver vurdering**.
4. **Intern politik** – fx DPIA for alle højrisiko-AI-systemer med personoplysninger. Det er ikke et lovkrav og
   vises som intern politik.

**Følsomme oplysninger og strafbare forhold** tæller begge i art. 35(3) og som WP248-kriterium, men ellers gælder
der forskellige regler:
- **Følsomme oplysninger efter art. 9** (helbred, genetik, biometri m.fl.) kræver et grundlag i art. 9(2). Automatiske
  afgørelser er begrænset af art. 22(4), og de tæller i Datatilsynets liste pkt. 7.
- **Strafbare forhold (art. 10)**, fx i hvidvaskovervågning, kræver hjemmel i national ret: databeskyttelsesloven
  § 8, stk. 3, eller en særlov som hvidvaskloven. Du bliver spurgt om hjemlen. Art. 9(2), art. 22(4) og pkt. 7
  gælder ikke for disse oplysninger alene.

Har du ikke angivet typen af følsomme oplysninger, antages oplysninger efter art. 9.

**Ubesvarede spørgsmål antages på den strengeste måde** – fx antages et ukendt antal registrerede at være stort.
Bygger et krav i lag 1-2 kun på sådanne antagelser, står DPIA'en som **"Påkrævet, indtil spørgsmål er besvaret"**.
Begrundelsen markerer de antagne grundlag og nævner de spørgsmål, der kan ændre resultatet. Besvar dem i
registreringen. Indtil da kan DPIA'en ikke fravælges.

Er DPIA'en ikke påkrævet efter lag 1-2, træffer **den dataansvarlige** beslutningen efter DPO'ens rådgivning
(knappen **Træf beslutning** på vurderingen). Beslutningen gemmes med begrundelse og DPO'ens rådgivning i
revisionssporet. Ændres svarene, så screeningen ændres, bortfalder beslutningen og skal træffes igen. Indtil
beslutningen er truffet, lægges en DPIA til grund, når to eller flere kriterier er opfyldt.

**DPIA-siden og -dokumentet bygger på de samme svar som vurderingen.** Er to svar i modstrid, og vurderingen
derfor lægger det strengeste til grund (fx at tegning påvirker personer), gør screeningen det samme. Svar på
spørgsmål, der ikke længere er relevante, indgår ikke.

**Afgørende spørgsmål skal være besvaret**, før den dataansvarlige kan beslutte, at behandlingen ikke sandsynligvis
indebærer høj risiko. Det gælder fx antal registrerede, sammenkøring, lokationsdata og om et brud kan skade en
persons fysiske helbred. Ét af dem kan alene gøre DPIA'en påkrævet. Er et af dem ukendt, kan udfaldet ikke vælges i
beslutningen, og dialogen viser, hvilke spørgsmål der mangler. Du kan stadig beslutte, at der skal udføres en DPIA.
Det gælder også, hvilke følsomme oplysninger og hvilke registrerede der behandles, hvor længe, systemets rolle i
beslutninger og om personer evalueres systematisk.
En ældre beslutning om "ikke høj risiko", der er truffet med ubesvarede afgørende spørgsmål, lægges ikke til grund,
før spørgsmålene er besvaret, og en ny beslutning er truffet.

**Fraviger du formodningen** (to eller flere kriterier, men "ikke sandsynligvis høj risiko"), skal du begrunde for
**hvert opfyldt kriterium**, hvorfor det ikke medfører høj risiko. Felterne vises i beslutningen, når du vælger
det udfald. Begrundelserne gemmes på beslutningen og står i DPIA-dokumentet og dossieret.

## Udarbejd DPIA'en
Klik **Opret DPIA** på vurderingen. Skabelonen følger art. 35(7): beskrivelse af behandlingen, nødvendighed og
proportionalitet, risikovurdering, foranstaltninger, DPO'ens rådgivning og de registreredes synspunkter. Felter,
der kan udledes af registreringen, er forudfyldt.

Ændres registreringen, så der foreslås nye risici, vises de over knappen **+ Tilføj risiko** med knappen
**Tilføj foreslåede risici**. Tilføj og vurdér dem, eller begrund i afsnittet om foranstaltninger, hvorfor de ikke er
relevante.

De foreslåede risici er **ikke scoret**. Angiv sandsynlighed og konsekvens for hver risiko – før og efter
foranstaltninger. Ved siden af står den typiske score som hjælp. Scoren (1-16) er virksomhedens interne metode;
en høj restscore giver en advarsel, men afgør ikke selv, om restrisikoen er høj.

## Status og godkendelse
**Udkast → Til DPO-vurdering → Godkendt**. DPO'ens navn og rådgivning skal registreres før godkendelse.
Det gælder også beslutningen i screeningen ("DPIA påkrævet"/"ikke påkrævet"): angiv navnet på den DPO, der har
rådgivet (art. 35(2)). Har virksomheden konfigureret sine DPO'er, vælges DPO'en fra en liste; ellers skrives
navnet, som sammenlignes uden hensyn til store/små bogstaver og mellemrum.
**DPO'en rådgiver, men godkender ikke**: DPIA'en godkendes af den dataansvarlige, og løsningen afviser en
godkendelse fra den angivne DPO – og fra enhver konfigureret DPO, uanset om der er logget ind med login eller navn.

Før godkendelse angiver den dataansvarlige, om **restrisikoen er høj**, og begrunder det. Er den høj, vises et
rødt banner: Datatilsynet skal høres, før behandlingen påbegyndes (art. 36), og høringens reference/j.nr.
registreres. Er svarene i registreringen indbyrdes modstridende, kan DPIA'en ikke godkendes. DPIA'en kan hentes
som markdown.

### Godkendelsen bortfalder, når grundlaget ændres
En godkendelse er knyttet til det grundlag, den blev givet på: screeningen, de forudfyldte svar og de risici,
registreringen foreslår. Ændres svarene bagefter – også hvis det kun giver en ny foreslået risiko, fx når systemet
går fra ingen beslutning til beslutningsstøtte – markeres DPIA'en **Skal genbekræftes**, et åbent punkt oprettes, og vurderingen står som
*Afventer juridisk vurdering*, indtil DPIA'en er gennemgået og godkendt igen. Hændelsen logges som
*approval.needs_review*.

## Sammenhæng med FRIA
For højrisiko-AI skal der også laves en FRIA (AI Act art. 27). FRIA'en kan henvise til DPIA'en, så samme
analyse ikke laves to gange (art. 27(4)). Se [Dokumenter](06-dokumenter.md).
