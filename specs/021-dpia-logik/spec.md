# Spec 021 – Skærpet DPIA-logik

**Status:** I gang (F8 implementeret) · **Kilde:** intern gennemgang af vurderingslogikken (15.12.2026), fund F1–F8

## Baggrund
En gennemgang af DPIA-screeningen fandt otte svagheder i, hvordan ukendte og forkerte svar behandles. Specen
samler rettelserne. De implementeres i rækkefølgen F8, F4, F3, F1, F7, F5/F6 og F2 (F2 kræver DPO-beslutning).

| Fund | Kort | Status |
|---|---|---|
| F8 | "Ingen høj risiko" kan besluttes, mens afgørende svar er ukendte → falsk grøn | **Implementeret** |
| F4 | Profilering er ikke indbygget for svindel, AML, markedsføring og skade | Planlagt |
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
