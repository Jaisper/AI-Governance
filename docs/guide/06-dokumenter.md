# Dokumenter

Ud over DPIA'en udløser svarene en række dokumenter. De vises under **Dokumenter, der skal udarbejdes** på
vurderingen med status og hvorfor de er udløst. Felterne er forudfyldt ud fra registreringen, og hvert felt har
en vejledning.

## Dokumenttyper
| Dokument | Udløses når | Grundlag |
|---|---|---|
| **Er det et AI-system?** | Det er uklart, om teknikken er AI (fx klassisk statistik eller regelmotor) | AI Act art. 3(1) og Kommissionens retningslinjer |
| **Inputdata og udbyderens oplysninger** | Højrisiko-AI, som virksomheden bruger (idriftsætter) | AI Act art. 26(4) og 26(9) |
| **Grundlagsnotat** – grundlag for behandlingen | Systemet bruger personoplysninger | GDPR art. 5-6, 9, 10 og 22(4); databeskyttelsesloven §§ 7-8; FAL § 3 a; AI Act art. 4a |
| **FRIA** – konsekvensanalyse for grundlæggende rettigheder | Højrisiko-AI efter bilag III pkt. 5 c (liv/sundhed) | AI Act art. 27 |
| **Input til fortegnelsen (art. 30)** | Systemet behandler personoplysninger | GDPR art. 30 |
| **Linje i DORA-informationsregistret** | Ekstern IKT-leverandør indgår | DORA art. 28(3), ITS om informationsregistret |
| **TIA** – vurdering af overførslens virkning | Personoplysninger kan overføres til eller tilgås fra et land uden for EU/EØS på standardkontraktbestemmelser, BCR eller uafklaret grundlag – **ikke** ved tilstrækkelighedsafgørelse (fx EU-US Data Privacy Framework) | GDPR art. 46(1), C-311/18 (Schrems II), EDPB-anbefalinger 01/2020 |
| **TPA** – leverandørvurdering | Ekstern IKT- eller AI-leverandør indgår | DORA art. 28(4)-(5) og art. 29 |
| **Exitstrategi for IKT-tjeneste** | Ekstern leverandør og kritisk/vigtig funktion | DORA art. 28(8) |
| **Tekster til kunder og andre berørte** | Gennemsigtighedspligt, art. 22-afgørelser, forklaringsret | AI Act art. 50 og 86, GDPR art. 13-14 og 22 |
| **Outsourcingvurdering** | Leverandøren udfører en kritisk/vigtig funktion for selskabet (outsourcing efter Solvens II – ikke det samme som en IKT-tjeneste) | Solvens II art. 49, FIL |
| **Medarbejderinformation** | Højrisiko-AI på arbejdspladsen, eller AI i HR og medarbejderovervågning | AI Act art. 26(7); samarbejdsaftalen |
| **Teknisk dokumentation (bilag IV)** | Højrisiko-AI, som virksomheden selv udvikler (udbyder) | AI Act art. 10, 11, 13 og 14; bilag IV |
| **Overensstemmelse og registrering** | Højrisiko-AI, som virksomheden selv udvikler (udbyder) | AI Act art. 43 og 47-49; bilag VI |
| **GPAI-dokumentation** | Virksomheden udvikler selv en generel AI-model, som andre kan bruge | AI Act art. 53-55 |
| **Misbrugsværn** | Virksomheden udvikler et system, der kan lave realistiske billeder, video eller lyd af personer | AI Act art. 5(1)(ba)/(bb) og 5(1a) |
| **Dokumentation af undtagelse fra højrisiko** | Bilag III-system, hvor art. 6(3)-undtagelsen er gjort gældende (systemet behandles som højrisiko, indtil Legal/Compliance har godkendt) | AI Act art. 6(4) |


## Dokumenter, der opfylder krav her i løsningen
Krav, der ejes af **AI Governance**, opfyldes ved at udarbejde og godkende et dokument her. Når dokumentet er
godkendt, sættes kravene automatisk til **Implementeret** med dokumentets id som henvisning (se
*Sådan implementeres krav* under Vurderingen).

- **Er det et AI-system?** Udløses, når registreringen ikke entydigt viser, om teknikken er AI. Notatet gennemgår
  definitionen: udleder systemet selv, hvordan det skaber output, eller følger det kun regler, som mennesker har
  skrevet? Vælg konklusionen – AI-system eller ikke – før godkendelse. Revurdér, hvis teknikken ændres.
- **Grundlagsnotat.** Ét notat om, hvorfor systemet lovligt må bruge personoplysningerne, i drift og til træning.
  Notatet viser kun de afsnit, der er relevante: følsomme oplysninger (fx helbred), strafbare forhold, automatiske
  afgørelser på grundlag af følsomme oplysninger, arveanlæg og slægtninges sygdomme, og brug af følsomme
  oplysninger til at teste for bias. Ét godkendt notat opfylder alle de tilhørende krav. For fasttrack-agenter
  dækker platformens behandlingsgrundlag.
- **Inputdata og udbyderens oplysninger.** Når virksomheden bruger et højrisikosystem, som andre har udviklet:
  hvilke data sender I ind, er de relevante og repræsentative for formålet, og hvilke af udbyderens oplysninger er
  brugt i DPIA'en.
- **Medarbejderinformation.** Hvad medarbejderne og samarbejdsudvalget er informeret om, hvornår og hvordan. Ved AI
  i HR også saglighed og proportionalitet.

**Når virksomheden selv udvikler systemet (udbyder).** Udvikler I selv et højrisikosystem – fx en model til
helbredsvurdering ved tegning – er I udbyder, og der udløses fire dokumenter mere:

- **Teknisk dokumentation (bilag IV)** samler beskrivelsen af systemet, udvikling og arkitektur, data og
  datastyring, menneskeligt tilsyn i designet, test, ydeevne og brugsanvisningen til dem, der bruger systemet. Krav,
  der følges op i Decision Focus (risikostyring, nøjagtighed, overvågning efter markedsføring), henvises der til.
- **Overensstemmelse og registrering**: intern kontrol efter bilag VI, EU-overensstemmelseserklæringen,
  CE-mærkning og registreringsnummeret i EU-databasen. Dokumentet henviser automatisk til den tekniske dokumentation.
- **GPAI-dokumentation**, hvis I udvikler en generel AI-model, som andre bygger videre på.
- **Misbrugsværn**, hvis systemet kan lave realistiske billeder, video eller lyd af personer. Konklusionen
  »ikke tilstrækkelige« opfylder ikke kravet, og systemet må ikke tages i brug.

Felter med *[angiv …]* skal udfyldes, før dokumentet kan sendes til gennemgang eller godkendes.

## Fortegnelsen over behandlinger (art. 30)
Selve fortegnelsen ligger i selskabets **Excel-fortegnelse**. Løsningen laver en færdig **linje** hertil:
- **⧉ Kopiér linje** (eller **Kopiér med overskrifter**) – indsæt direkte i Excel (tabulatorsepareret).
- **⬇ CSV** – linjen som fil, eller **alle linjer** for hele inventaret (semikolon-separeret, åbner korrekt i dansk Excel).

**Slettefrister** er forudfyldt med én linje pr. type oplysninger: input, output, logs og – hvis I selv træner
modellen – træningsdata og den trænede model. Fristerne skal du hente i selskabets slettepolitik og skrive ind,
hvor der står *[angiv …]*: hvor længe, og fra hvornår (fx »5 år efter sagens afslutning«). Er systemet højrisiko,
står det i linjen om logs, at de skal gemmes i mindst 6 måneder. Slet linjer, der ikke passer. Linjen kan ikke
markeres som overført, før alle *[angiv …]* er udfyldt.

Når linjen er overført, markeres dokumentet **Overført til fortegnelsen**.

## DORA-informationsregistret
Linjen indeholder felterne fra ITS-skabelonerne (B_02.02, B_05.01, B_06.01, B_07.01) og eksporteres på samme
måde som art. 30-linjen.

## TIA og leverandørvurdering (TPA)
De to dokumenter udløses kun, når de er relevante:

- **TIA** kræver tre ting: systemet behandler personoplysninger, data kan overføres til eller tilgås fra et
  tredjeland (cloud uden for EU/EØS, eller leverandørens support og underdatabehandlere), og overførslen bygger på
  standardkontraktbestemmelser eller BCR. Ved en tilstrækkelighedsafgørelse kræves ingen TIA. Bygger overførslen
  på en undtagelse i art. 49, sendes grundlaget til Legal/DPO. "Ved ikke" behandles som en overførsel, der
  kræver en TIA – også når spørgsmålet ikke er besvaret, eller det ikke er oplyst, hvor data behandles. TIA'en
  følger EDPB's seks trin, godkendes af DPO og revurderes mindst hvert år. Genåbn den straks ved en ny
  underdatabehandler, ny lovgivning i modtagerlandet eller en ny tilstrækkelighedsafgørelse.
- **TPA** udløses, når en ekstern IKT- eller AI-leverandør indgår – ikke for systemer, der er udviklet og drives
  internt uden eksterne tjenester. Den vurderer leverandøren før aftaleindgåelse: kritikalitet, due diligence,
  risici og koncentration, AI-specifikke forhold (fx om leverandøren træner på jeres data) og interessekonflikter.
  Første afsnit angiver, om aftalen allerede er indgået – så er vurderingen en efterfølgende vurdering.

**Konklusion:** TIA og TPA har en fast konklusion, der skal vælges før godkendelse. Kun en positiv konklusion
("Overførslen kan ske …" / "Leverandøren er godkendt …") opfylder kravet. Konkluderer TIA'en, at overførslen ikke
må ske, eller afvises leverandøren, står kravet fortsat åbent, og vurderingen afventer juridisk vurdering, indtil
overførslen er stoppet eller aftalen er afviklet.

For fasttrack-agenter er begge dokumenter lavet én gang for Microsoft-aftalen og vises som **Dækket af platformen**.
Fortegnelsens linje om tredjelandsoverførsel viser grundlaget og henviser til TIA'en.

## Arbejdsgang
**Udkast → Til gennemgang → Godkendt** (gennemgang kun, hvor dokumenttypen kræver det, fx FRIA hos Compliance).
Ændres svarene, så dokumentet ikke længere er udløst, bevares det som dokumentation med en markering. Når alle dokumenter for et krav er
godkendt, sættes kravet automatisk til **Implementeret**.

En godkendelse gælder det grundlag, dokumentet blev godkendt på (de svar og fakta, dokumentet bygger på). Ændres
dette grundlag, markeres dokumentet **Skal genbekræftes**. Udvides en dokumenttype med nye felter i en ny version
af løsningen, bliver dokumentet kun *Skal genbekræftes*, hvis det ændrer det forudfyldte indhold. Er dokumentet
markeret, kravet skal genbekræftes, og vurderingen afventer
juridisk vurdering, indtil dokumentet er gennemgået og godkendt igen. Status til målsystemerne er da
`needs_review`.

## Forslag og forudfyldning
Knappen **Brug forslag** indsætter løsningens forslag i et felt ud fra svarene (fx berørte persongrupper,
kategorier af oplysninger). Gennemgå altid forslaget – det er et udgangspunkt, ikke en konklusion.

## Eksport
Hvert dokument kan hentes med **⬇ Markdown** (til Word/SharePoint) og registerlinjer som CSV. Dokumentstatus sendes til
Decision Focus (fx FRIA-status, exitstrategi-status).

## FRIA – underretning
Efter art. 27(3) skal markedsovervågningsmyndigheden underrettes om resultatet. Feltet "Underretning" skal
udfyldes før godkendelse. Hvilken myndighed (forventeligt Finanstilsynet, art. 74(6)) er markeret "verificér". FRIA-pligten gælder fra
2. december 2027 og vises indtil da som et fremtidigt krav.
