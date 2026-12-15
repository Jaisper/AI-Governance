# Spec 021 – Skærpet DPIA-logik

**Status:** I gang (F8 og F4 implementeret) · **Kilde:** intern gennemgang af vurderingslogikken (15.12.2026), fund F1–F8

## Baggrund
En gennemgang af DPIA-screeningen fandt otte svagheder i, hvordan ukendte og forkerte svar behandles. Specen
samler rettelserne. De implementeres i rækkefølgen F8, F4, F3, F1, F7, F5/F6 og F2 (F2 kræver DPO-beslutning).

| Fund | Kort | Status |
|---|---|---|
| F8 | "Ingen høj risiko" kan besluttes, mens afgørende svar er ukendte → falsk grøn | **Implementeret** |
| F4 | Profilering er ikke indbygget for svindel, AML, markedsføring og skade | **Implementeret** |
| F3 | Strafbare forhold (art. 10) behandles som art. 9-oplysninger | Planlagt |
| F1 | Hårdt "påkrævet" på antagelser vises som konstateret lovkrav | Planlagt |
| F7 | Godkendt DPIA genvurderes ikke, når svar bag risikokataloget ændres | Planlagt |
| F5 | DPIA-visning og -dokument screener på rå svar | Planlagt |
| F6 | Huller i listen over afgørende svar | Planlagt |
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
