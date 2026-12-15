# Spec 021 – Skærpet DPIA-logik

**Status:** I gang (F8, F4, F3, F1 og F7 implementeret) · **Kilde:** intern gennemgang af vurderingslogikken (15.12.2026), fund F1–F8

## Baggrund
En gennemgang af DPIA-screeningen fandt otte svagheder i, hvordan ukendte og forkerte svar behandles. Specen
samler rettelserne. De implementeres i rækkefølgen F8, F4, F3, F1, F7, F5/F6 og F2 (F2 kræver DPO-beslutning).

| Fund | Kort | Status |
|---|---|---|
| F8 | "Ingen høj risiko" kan besluttes, mens afgørende svar er ukendte → falsk grøn | **Implementeret** |
| F4 | Profilering er ikke indbygget for svindel, AML, markedsføring og skade | **Implementeret** |
| F3 | Strafbare forhold (art. 10) behandles som art. 9-oplysninger | **Implementeret** |
| F1 | Hårdt "påkrævet" på antagelser vises som konstateret lovkrav | **Implementeret** |
| F7 | Godkendt DPIA genvurderes ikke, når svar bag risikokataloget ændres | **Implementeret** |
| F5 | DPIA-visning og -dokument screener på rå svar | Rettet |
| F6 | Huller i listen over afgørende svar | Rettet |
| F2 | Generativ AI tæller altid som ny teknologi | Afventer DPO |

## F8 – Ingen fravalg af DPIA på ukendte afgørende svar

### Problem
Er et afgørende svar ukendt (`decisive_answers` i `knowledge/gdpr/dpia.yaml`), bliver screeningen mindst
"kræver vurdering". Den dataansvarlige kunne alligevel registrere "behandlingen indebærer sandsynligvis ikke høj
risiko". Beslutningen gjaldt, så længe svaret forblev ukendt, og systemet kunne få status "complete" – også når
det ukendte svar alene ville gøre DPIA'en påkrævet (fx brud med fysisk skade, Datatilsynets liste pkt. 8).

### Krav
- **FR-1** `record_decision(kind="dpia_screening", outcome="no_high_risk")` afvises, så længe screeningen har
  ukendte afgørende svar. Fejlbeskeden nævner spørgsmålene med deres tekst.
- **FR-2** Udfaldet "der skal udføres en DPIA" kan fortsat registreres med ukendte svar (det er det forsigtige valg).
- **FR-3** Klassifikationen lægger ikke en "ingen høj risiko"-beslutning til grund, hvis screeningen har ukendte
  afgørende svar – heller ikke en beslutning, der er gemt før denne rettelse. Status bliver
  `pending_controller_decision`, og der rejses et legal review-flag (`dpia_decision_unknown_answers`), der nævner
  spørgsmålene.
- **FR-4** Beslutningsdialogen deaktiverer udfaldet "ikke sandsynligvis høj risiko" og forklarer hvorfor, når der er
  ukendte afgørende svar.
- **FR-5** Brugervejledningen (kap. 5) beskriver reglen.

### Accept
- Probe-scenariet fra gennemgangen (4 ukendte afgørende svar) kan ikke ende som `decided_not_required`/"complete".
- Golden master er uændret (0 af 3012). Regelversionen er uændret (vidensbasen røres ikke).
- En foreløbigt gældende beslutning (specs/014 FR-1), som livscyklussen har kontrolleret under alle mulige svar på
  nye spørgsmål, blokeres ikke.

## F4 – Profilering ud fra anvendelsen (GDPR art. 4(4))

### Problem
Effektiv profilering (`ai_act.profiling_effective`) var kun indbygget for AI Act-bilag III 4a/4b/5c. For svindel,
hvidvask og markedsføring afgjorde svaret alene. Et "nej" til profilering ved svindelscoring i stort omfang fjernede
derfor både art. 35(3)(a) og Datatilsynets liste pkt. 6, og et ubesvaret spørgsmål uden for bilag III talte som
ingen profilering. Det strider mod forsigtighedsprincippet.

### Krav
- **FR-6** Vidensbasen (`knowledge/rules/classification.yaml`, `gdpr_profiling`) angiver anvendelser, der efter GDPR
  art. 4(4) **altid** er profilering (tegning, svindel, hvidvask), og anvendelser, hvor profilering **formodes**
  (markedsføring, skade/TAE, sundhed, rekruttering, medarbejderovervågning).
- **FR-7** Ved en "altid"-anvendelse er profilering effektiv uanset svaret. Et "nej" tilsidesættes med et åbent punkt.
  Faktum `gdpr.inherent_profiling` sættes med begrundelse og reference.
- **FR-8** Ved en "formodet" anvendelse antages profilering, når spørgsmålet ikke er besvaret. Et "nej" respekteres,
  men giver et åbent punkt.
- **FR-9** FR-7 og FR-8 gælder kun, når der behandles personoplysninger, og der ikke er svaret nej til, at output
  påvirker personer.
- **FR-10** Hvidvaskovervågning, der angives ikke at påvirke personer, er en modstrid (`individual_use_without_persons`).

### Golden master
855 af 3012 tilfælde afveg og er opdateret bevidst (`--update`):
- 415 tilfælde: kun begrundelsestekster (det nye faktum `gdpr.inherent_profiling` har en begrundelse).
- 404 tilfælde: et nyt åbent punkt (et "nej" til profilering er tilsidesat eller bør kontrolleres).
- 92 tilfælde: effektiv profilering er ændret. Heraf ændrer 3 art. 6(3)-status, og 2 går fra "DPIA formodes
  påkrævet" til "DPIA påkrævet".
- 11 tilfælde: det nye konsistenstjek for hvidvask (3 skifter status til "inconsistent").
Kategorierne overlapper.

Regelversionen ændres fra `58501d3f8092` til `d006b9d5d4f8` (CHANGELOG).

## F3 – Strafbare forhold (art. 10) adskilles fra art. 9

### Problem
Spørgsmålet `special_categories` omfatter både følsomme oplysninger efter art. 9 og strafbare forhold efter art. 10,
og alt efterfølgende brugte det samlede svar. Oplysninger om strafbare forhold alene (fx hvidvaskovervågning) udløste
derfor regler, der kun gælder art. 9:
- Datatilsynets liste pkt. 7 ("følsomme oplysninger (særlige kategorier)");
- art. 22(4)-flaget og kravet GDPR-ART22-4, selv om art. 22(4) kun henviser til art. 9(1);
- spørgsmålet om grundlag i art. 9(2), selv om art. 10 kræver hjemmel i national ret (databeskyttelsesloven § 8);
- kravet PEN-HEALTH-DATA og risikoen for brud på helbredsoplysninger.

### Krav
- **FR-11** `gdpr.special_categories` bevares som det brede begreb (art. 9 og 10). Det bruges, hvor begge er omfattet:
  WP248 kriterium 4, art. 35(3)(b) og stort omfang.
- **FR-12** Nye fakta `gdpr.art9_data` og `gdpr.criminal_data` afledes af `special_data_types`. Er typerne ikke
  oplyst, antages art. 9-oplysninger (konservativt). Strafbare forhold kræver, at typen er valgt.
- **FR-13** Datatilsynets liste pkt. 7, art. 22(4)-flaget, GDPR-ART22-4, PEN-HEALTH-DATA, art. 9-grundlaget
  (spørgsmål og flag) og risikoen `health_breach` gælder kun `gdpr.art9_data`.
- **FR-14** Nyt spørgsmål `art10_basis` (databeskyttelsesloven § 8, stk. 3, eller særlov), når strafbare forhold er
  valgt. Ubesvaret giver et åbent punkt; "ved ikke" giver juridisk vurdering (`art10_basis`).
- **FR-15** Nyt krav GDPR-ART10 (art. 10; databeskyttelsesloven § 8, stk. 3-5), verificeret i primærkilden
  (EUR-Lex og LBK nr. 289 af 2024).
- **FR-16** Art. 30-fortegnelsens kategorilinje skelner mellem art. 9 og art. 10.

### Golden master
Det nye spørgsmål forskyder golden masters tilfældige svargenerator, så alle 3012 fingeraftryk er nye
(`--update`). For at kunne forklare ændringen er de samme 3012 input klassificeret før og efter rettelsen.
290 tilfælde ændrer sig materielt:
- 290 får kravet GDPR-ART10 (strafbare forhold valgt).
- 262 får et nyt åbent punkt (hjemlen for strafbare forhold mangler).
- 30 mister art. 22(4)-flaget og GDPR-ART22-4 (kun art. 10-oplysninger).
- 13 mister PEN-HEALTH-DATA, og 3 mister art. 9-grundlagsflaget.
- 11 mister Datatilsynets liste pkt. 7. DPIA-vurderingen er uændret i alle tilfælde, fordi andre grundlag gælder.
- 1 skifter status fra "complete" til "pending_answers".
Kategorierne overlapper.

Regelversionen ændres fra `d006b9d5d4f8` til `d59f0e7cbf71` (CHANGELOG).

## F1 – Antagelser i hårde DPIA-grundlag

### Problem
Ubesvarede spørgsmål antages på den strengeste måde (fx følsomme oplysninger, stort omfang, art. 22, børn). En næsten
tom registrering gav derfor "DPIA påkrævet" efter art. 35(3)(b) og Datatilsynets liste pkt. 5 og 7. Begrundelsen
fremstillede antagelserne som konstaterede lovkrav, og statusbilledet skelnede ikke mellem "påkrævet" og
"påkrævet, indtil spørgsmålene er besvaret".

### Krav
- **FR-17** `knowledge/gdpr/dpia.yaml` får `assumptions`: for hvert spørgsmål det gunstigste svar (`benign`) og de
  afledte fakta, der byggede på antagelsen (`facts`). Indbygget profilering (F4) er ikke en antagelse (`unless`).
- **FR-18** Er et hårdt grundlag (lag 1-2) opfyldt, screenes igen med det gunstigste svar på alle relevante, ubesvarede
  spørgsmål i `assumptions`. Grundlag, der ikke længere er opfyldt, er antaget (`assumed_basis`, faktum
  `gdpr.dpia_assumed_basis`). De spørgsmål, der hver for sig kan fjerne et antaget grundlag, nævnes; kan intet
  spørgsmål det alene, nævnes alle.
- **FR-19** Hviler alle hårde grundlag på antagelser, er status `required_pending_answers` ("Påkrævet, indtil
  spørgsmål er besvaret"). Vurderingen er fortsat `required`: DPIA'en kan ikke fravælges, og `gdpr.dpia_required` er sand.
- **FR-20** Begrundelsen markerer antagne grundlag og nævner spørgsmålene. Der rejses et åbent punkt
  (`dpia_required_assumed`, `missing_answer`), så vurderingen afventer svar.

### Golden master
Det nye faktum `gdpr.dpia_assumed_basis` indgår i alle fingeraftryk, så alle 3012 er nye (`--update`). På de samme
input ændrer 1174 tilfælde sig materielt:
- 1174 får det åbne punkt `dpia_required_assumed` (mindst ét hårdt grundlag hviler på antagelser).
- 64 skifter status fra `required` til `required_pending_answers` (alle hårde grundlag er antaget).
- 13 skifter vurderingsstatus til "afventer svar" (11 fra "complete", 2 fra "afventer juridisk vurdering").
- Om en DPIA er påkrævet (`gdpr.dpia_required`), ændres i intet tilfælde.

Regelversionen ændres fra `d59f0e7cbf71` til `c4d24ab1eaff` (CHANGELOG).

## F7 – Risikokataloget i DPIA'ens grundlag

### Problem
En godkendt DPIA var bundet til screeningen og skabelonens forudfyldte svar. Svar, der kun styrer risikokataloget
(fx `decision_role`), indgik ikke. Gik et system fra "ingen beslutning" til beslutningsstøtte efter godkendelsen,
foreslog kataloget en ny risiko (automation bias), men DPIA'en blev ikke markeret til genvurdering. Risici blev
desuden kun foreslået, når DPIA'en blev oprettet.

### Krav
- **FR-21** DPIA'ens godkendelsesgrundlag (`lifecycle.basis_values`) omfatter de risici, kataloget foreslår ud fra
  registreringen nu (`catalogue`, `dpia.catalogue_ids`). Ændres de, er godkendelsen forældet (art. 35(11)).
- **FR-22** En godkendelse fra før specs/021 har intet katalog. Den aktuelle værdi bliver udgangspunkt ved første
  genberegning, uden at godkendelsen forældes (samme princip som specs/016 FR-2).
- **FR-23** `GET /api/systems/{id}/dpia` returnerer `missing_risks`: katalogrisici, registreringen foreslår nu, men som
  ikke er i DPIA'en. DPIA-siden viser dem med knappen "Tilføj foreslåede risici".
- **FR-24** Teksten for en forældet DPIA-godkendelse nævner de foreslåede risici.

### Afgrænsning
Fjerner brugeren bevidst en foreslået risiko, foreslås den igen, så længe registreringen udløser den. Banneret beder
om en begrundelse i afsnittet om foranstaltninger. Det blokerer ikke status-flowet.

### Golden master og regelversion
Klassifikationen er uændret (0 af 3012 afviger), og vidensbasen er uændret, så regelversionen er fortsat `c4d24ab1eaff`.

## F5 – Screening på de samme svar som klassifikationen

### Problem
Klassifikationen anvender konsistenstjekkenes antagelser (fx "tegning, men påvirker ikke personer" → påvirker
personer) og ser bort fra svar på spørgsmål, der ikke længere er relevante. DPIA-siden, DPIA-dokumentet, artefakterne og
risikoforslagene screenede derimod på de rå svar. I et tegningstilfælde med det modstridende svar viste DPIA-siden
derfor færre grundlag (uden art. 35(3)(a) og Datatilsynets liste pkt. 5) end vurderingen.

### Krav
- **FR-25** `classification.effective_answers` giver svarene efter konsistenstjekkenes antagelser; `_inputs` bruger
  samme funktion (`_apply_consistency`).
- **FR-26** `dpia.answers_for(system)` udelader svar på ikke-relevante spørgsmål (`stale_answers`, som
  `lifecycle.recompute`) og anvender `effective_answers`. Den bruges af `screening_for` (DPIA-side, API, CLI og
  dokument), `proposed_risks` og artefakternes kontekst.

## F6 – Komplette afgørende svar

### Problem
Listen over afgørende svar (`decisive_answers`), der forhindrer vurderingen "ikke indikeret", manglede svar, som
screeningen bygger på: hvilke følsomme oplysninger, hvilke registrerede, varighed, beslutningsrolle, outputtets
betydning og systematisk evaluering. Var de ubesvaret, kunne screeningen ende som "ikke indikeret".

### Krav
- **FR-27** `decisive_answers` udvides med `special_data_types`, `data_subjects`, `processing_duration`,
  `decision_role`, `output_determining` og `evaluation_systematic`. Et spørgsmål tæller kun, når det er relevant.
- **FR-28** Svar, som screeningen bruger uden at være afgørende, står i `not_decisive` med begrundelse: `use_cases`
  (skal besvares før risikoklassen, eget åbent punkt) og `techniques` (eget åbent punkt; ny teknologi afgøres af
  `technology_maturity`).
- **FR-29** En test kontrollerer, at hvert `answers.X` i `dpia.yaml` står i én af de to lister, og at svarene bag de
  fakta, screeningen bruger, er afgørende.

### Golden master
Listen over ukendte afgørende svar indgår i beslutningsgrundlaget `gdpr.dpia_basis`, så 1176 af 3012 fingeraftryk
ændres (`--update`). På de samme input ændres kun ét tilfælde materielt: en tidligere "DPIA påkrævet"-beslutning er
truffet på et grundlag, hvor listen over ukendte svar nu er længere, og bliver derfor forældet (status afventer
juridisk vurdering). Ingen screeningsvurdering ændres. F5 ændrer ikke klassifikationen, som allerede brugte de
justerede svar.

Regelversionen ændres fra `c4d24ab1eaff` til `f6760a3699b4` (CHANGELOG).
