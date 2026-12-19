# 04 – Udviklingsforløbet

Kapitlet redegør for hele forløbet fra første commit til den aktuelle version. Kilderne er git-historikken på
`main` (36 commits, 8.–14.12.2026), specs 001–016, `knowledge/CHANGELOG.md` og testsuiten. Hvordan arbejdet er
organiseret og styret, herunder brugen af Claude Code, står i [kapitel 05](05-udviklingsproces-og-claude-code.md).

## 1. Overblik

| Fase | Periode | Indhold | Specs | Commits |
|---|---|---|---|---|
| A. Fundament og funktionalitet | 8.–11.12 | Regelmotor, intake, integrationer, web, pension, demo, arkivering, DPIA, dokumenter, vejledning | 001–008 | `2af6bf7` – `a24bb62` |
| B. Uafhængig revision og fase 0 | 12.12 | Revision (30 fund) → ingen falske grønne klassifikationer | 009 | `47f7ea6` |
| C. Fasttrack | 12.12 | Copilot Studio-agenter på 3-5 minutter | 010 | `cf2ffdf` – `fad205a` |
| D. Second-level review og juridisk afhjælpning | 12.–13.12 | Review (31 fund) → kildetyper, verifikation, beslutninger, DPIA-lag, DORA, Solvens II | 011 | `5cf9ec6` |
| E. Review efter fase 2 | 13.12 | Review (10 fund) → livscyklus og GDPR-fuldstændighed | 012, 013 | `c4f6bda`, `1a26638` |
| F. Review efter fase 4 | 13.12 | Review (9 fund) → driftshærdning | 014 | `edc3ce5` |
| G. TIA og TPA | 14.12 | Tredjelandsoverførsel og leverandørvurdering, kun når de er relevante | 015 | `a286a65` |
| H. Review efter TIA/TPA | 14.12 | Review (7 fund) → udrulningssikre godkendelser m.m. | 016 | `4c1c58e` |
| I. Teknisk dokumentation og sikkerhed | 14.12 | Dokumentation til IT-sikkerhed og udvikling. Sikkerhedsfund fra dokumentationen rettet | 017, 018 | `94f7f8b` ff. |
| J. Klar til formel kodegennemgang | 14.12 | Golden master, klassifikationen i trin, én rutetabel, webfladen i moduler, docstrings, lint og dækning i CI. Værn mod formelinjektion i CSV | 019, 020 | specs/019, 020 |
| K. Review af vurderingslogikken | 15.12 | Review af DPIA-logikken (8 fund) → skærpet DPIA-logik; først: intet fravalg af DPIA på ukendte afgørende svar (F8). Spørgsmål i hverdagssprog til forretningen. Forudfyldte slettefrister i art. 30-inputtet. Vejledning i at implementere krav i det system, der ejer dem, med krav om evidens og begrundelse. Skabeloner for krav, der opfyldes i løsningen | 021–025 | specs/021–025 |

**I tal**

| Mål | Ved første commit | Nu |
|---|---|---|
| Testfunktioner (testtilfælde inkl. parametrisering) | 33 | 377 (429: 428 bestået, 1 sprunget over) |
| Testfiler | 5 | 27 |
| Krav i vidensbasen | – | 86 (57 verificeret i primærkilde, 21 ikke verificeret, 8 afventer juridisk vurdering) |
| Spørgsmål | – | 74 |
| Dokumenttyper | 0 | 17 + DPIA |
| API-ruter | – | 41 |
| Review-fund behandlet | – | 87 (30 + 31 + 10 + 9 + 7) |

## 2. Fase A – fundament og funktionalitet (8.–11.12.2026)

| Dato | Commit | Spec | Hvad og hvorfor |
|---|---|---|---|
| 8.12 | `2af6bf7` | 001 | **Fundament.** Constitution (8 principper), spec, plan, research, datamodel, kontrakter (CLI, connectors, API). Deterministisk klassifikation (AI Act, DORA, GDPR), kravafledning fra YAML, SQLite-store med hash-kædet audit, CLI-intake, Claude-agent med manuel tool-loop, connectors til ServiceNow, Decision Focus og ARIS, dossier. 33 tests |
| 8.12 | `e86aa30` | 002 | **Webbrugerflade.** FastAPI + vanilla JS. Flow: Registrering → Vurdering → Integration → Dossier. Panelet "Regulatorisk billede" opdateres for hvert svar |
| 8.12 | `df58ebf` | 003 | **Pensionsselskab.** Målgruppen fastlagt (constitution 1.1.0). `pension.yaml` (Solvens II, EIOPA, IDD, FAL, hvidvask), referencescenarier: TAE-helbredsvurdering, TAE-sagsbehandling, pensionsassistent, levetidsmodel |
| 8.12 | `4e11e38`, `ca2e4e3` | 004 | **Browser-demo.** Endpoint-logikken flyttet til transportuafhængig `api.py`, så samme kode kører i FastAPI og Pyodide. GitHub Pages-workflow |
| 8.12 | `7619bff` | 005 | **Arkivering** i stedet for sletning. Revisionssporet bevares |
| 8.12 | `0359001`, `54810bb`, `82eb2d4` | – | Titellinjen fastlagt: "AI Governance" med "AI Control Tower" under (konfigurerbar i settings) |
| 8.12 | `dab29d7` | 006 | **DPIA.** Screening (art. 35(3), Datatilsynets liste, EDPB-kriterier, intern politik) og konsekvensanalyse efter art. 35(7) med risikokatalog |
| 8.12 | `a44fda6` | 007 | **Dokumentmotor.** Dokumenttyper som YAML: FRIA, art. 30-input, DORA-register, exitstrategi, kundetekster, Solvens II-outsourcing, art. 6(4) |
| 9.12 | `a38aedb` | – | Hjælpetekst, "Hvorfor spørger vi?" og hjemmel på alle spørgsmål og dokumentfelter |
| 9.12 | `680f4a3` | 006 | DPIA-kriteriet "ny teknologi" kun, når AI påvirker enkeltpersoner |
| 9.12 | `ecd6c1c` | – | Visuel identitet: farver og typografi |
| 9.12 | `800358f`, `40c93a4` | 008 | **Brugervejledning** i appen med søgning, "?"-links og "Spørg vejledningen" (Claude, kun med vejledningen som grundlag). Cache-busting af statiske filer |
| 10.12 | `49f7c93`, `9823de6`, `7b5104d` | – | Kravbibliotek: kolonnebredder, links til EUR-Lex, hjælpetekst på forbudte praksisser |
| 11.12 | `04dc9e6` | – | Forretningspræsentation (`docs/praesentationer/`) og rettelse i tidslinjen |
| 11.12 | `b86b499`, `a24bb62` | – | Logo og favicon. Rettelse af hover-farve |

## 3. Fase B – uafhængig revision og fase 0 (12.12)
- En samlet **juridisk, regulatorisk og teknisk revision** af `a24bb62` gav 30 fund (F-01 – F-30).
- Fund, der kunne give et **falsk grønt lys**, blev rettet først (`47f7ea6`, specs/009):
  - Indbygget profilering i bilag III 4(a), 4(b) og 5(c), så art. 6(3) ikke kan bruges.
  - Art. 6(3)-undtagelsen er udbyderens og kræver leverandørens art. 6(4)-dokumentation.
  - Krydstjek mod forbuddene i art. 5.
  - Ubesvarede spørgsmål giver risikoklassen "Ikke fastlagt" og forsigtige antagelser.
  - Synkronisering kræver en færdig og bekræftet registrering.
  - Tidslinjen er opdateret efter forordning (EU) 2026/1744.
- `dddce3c`: mobilvenligt layout og "Ikke fastlagt" i inventaret.

## 4. Fase C – fasttrack (12.12)
- `cf2ffdf` (specs/010): agenter, som medarbejdere bygger i Copilot Studio, registreres med otte stopspørgsmål.
  - "Nej" til alle udfylder resten med forsigtige faste svar.
  - "Ja" eller "ved ikke" sender agenten til fuld registrering.
  - **Samme klassifikation** som alle andre systemer.
- `81db819`, `3120f32`, `45f29a6`: Platformen dækker DPIA, art. 30, DORA-register og AI-oplysning via
  konfigurerede referencer. Antagelser vises som antagelser, og det vises, hvorfor faste svar er udfyldt.
- `fad205a`: medarbejdere er kun sårbare registrerede, når behandlingen handler om dem.

## 5. Fase D – second-level review og juridisk afhjælpning (12.–13.12)
Et dybere juridisk og teknisk review af `fad205a` gav 31 fund (R2-01 – R2-31). Afhjælpningen (`5cf9ec6`,
specs/011, den største enkeltændring: 65 filer) indførte:

- **Kildetype og verifikation pr. krav.** EU-ret, dansk ret, tilsynspraksis og intern politik kan ikke
  forveksles. Hvert krav har en verifikationsstatus. Primærkilder er læst: AI Act (konsolideret) og 2026/1744,
  GDPR, DORA, FAL, databeskyttelsesloven, Datatilsynets art. 35(4)-liste, WP248 og EIOPA's udtalelse.
- **Anvendelsesdatoer og overgangsregler.** Fremtidige krav, fx højrisiko fra 2.12.2027, adskilles fra
  gældende.
- **Menneskelige beslutninger** for art. 6(3) og den dataansvarliges DPIA-beslutning, bundet til deres grundlag.
- **Validering af modstridende svar.** Det blokerer godkendelser og synkronisering.
- **Roller:** DPO'en rådgiver, men godkender ikke. Den dataansvarlige beslutter.
- **Art. 22**, DPIA-lag, **hændelsesregler** (AI Act art. 73/26(5), DORA), Solvens II-outsourcing og flere
  pensionskrav.
- **Sporbarhedsmatricen** `docs/traceability.md` (genereret og testet).

## 6. Fase E – review efter fase 2 (13.12)
Review af `5cf9ec6` gav 10 fund (R3-01 – R3-10):

- `c4f6bda` (specs/012, **livscyklus**):
  - Godkendelser bindes til et fingeraftryk af deres grundlag og markeres *Skal genbekræftes*, når svarene
    ændres.
  - Vurderinger markeres *Forældede* ved ny regelversion eller passeret anvendelsesdato, og `aigov reassess`
    genberegner dem.
  - Art. 111(2) kræver faktisk ibrugtagning og Legals bekræftelse.
- `1a26638` (specs/013, **GDPR-fuldstændighed**):
  - Børn under 18 som sårbare registrerede.
  - Krav om oplysningspligt (art. 13-14), privacy by design (art. 25), sikkerhed (art. 32) og brud (art. 33-34).
  - GDPR-brud som parallelt hændelsesspor.
  - Regelversionen hasher kun **normativt** indhold, og `knowledge/CHANGELOG.md` er indført.
  - Fravalg af en formodet DPIA kræver begrundelse pr. kriterium.

## 7. Fase F – review efter fase 4 (13.12)
Review af `1a26638` gav 9 fund (R4-01 – R4-09). Afhjælpningen (`edc3ce5`, specs/014, **drift**) indførte:

- Transaktioner med `BEGIN IMMEDIATE`, så hash-kæden er lineær med flere processer. Samtidige ændringer afvises
  (`ConflictError`).
- Verifikation angives eksplicit pr. krav og arves aldrig.
- Nye påkrævede spørgsmål lader beslutninger og godkendelser gælde *foreløbigt*.
- Fasttrack-systemer migreres til nye faste svar.
- DPO-identitet via `roles.dpo`.
- Størrelsesgrænser på input.
- Visning af hændelsespligter.

## 8. Fase G – TIA og TPA (14.12)
`a286a65` (specs/015) kom på brugerens anmodning: TIA (GDPR art. 44-46, Schrems II, EDPB's seks trin) og
leverandørvurdering/TPA (DORA art. 28(4)) **udløses kun, når de er relevante**. To nye spørgsmål blev tilføjet:
adgang fra tredjelande og overførselsgrundlag. Fasttrack dækker begge via platformaftalen. Tre nye krav er
markeret *ikke kontrolleret*.

## 9. Fase H – review efter TIA/TPA (14.12)
Review af `a286a65` gav 7 fund (R5-01 – R5-07). Afhjælpningen (`4c1c58e`, specs/016) indførte:

- Godkendelser gemmer de værdier, de bygger på (`approved_values`). En ny skabelonreference gør dem kun forældede,
  hvis indholdet faktisk ændres. Det er afprøvet mod en database fra før udrulningen.
- Konservative overførselssvar: manglende hosting eller ubesvaret tredjelandsadgang antages at være overførsel.
- Strukturerede konklusioner (`outcome`) på TIA og TPA. En negativ konklusion opfylder ikke kravet.
- Legal-beslutningen `gdpr_art49` for undtagelser efter GDPR art. 49.
- Revurdering af TIA mindst årligt.

## 9a. Fase I – teknisk dokumentation og sikkerhedsrettelser (14.12)
- `94f7f8b` (specs/017): denne dokumentation, også i appen under **Teknisk dokumentation**.
- specs/018: Under arbejdet med dokumentationen blev der fundet sikkerhedssvagheder i koden. De blev rettet før
  den formelle kodegennemgang:
  - assistentsamtaler pr. bruger
  - kun mennesker bekræfter svar
  - CSRF-værn og sikkerhedsheadere
  - lukket OpenAPI
  - valgfrit krav om SSO-bruger
  - forankring af revisionssporet

## 9b. Fase J – klar til formel kodegennemgang (14.12)
specs/019 forbereder koden til, at en udvikler kan gennemgå og godkende den formelt
([kapitel 11](11-kodegennemgang.md)). Én commit pr. trin, så hvert trin kan gennemgås for sig:

1. **Golden master:** 3.012 svarkombinationer klassificeres og sammenlignes med et gemt fingeraftryk. Det er
   sikkerhedsnettet for resten af omstruktureringen.
2. **`classify()` i navngivne trin:** Én funktion på ca. 630 linjer blev til 21 trin med docstring og retsgrundlag.
   Golden master: 0 afvigelser; regelversionen er uændret.
3. **Én rutetabel:** FastAPI-ruterne genereres fra `_ROUTES`. `create_app` gik fra 227 til 79 linjer.
4. **Webfladen i ES-moduler:** `app.js` på 1.950 linjer blev til 16 moduler. HTML'en på 21 skærme er sammenlignet
   før og efter og er identisk.
5. **Hensigt i koden og værktøjer:** Modulhoveder og docstrings (offentlige funktioner og klasser med docstring: fra 89 til
   231; resten er tynde API-handlere og CLI-kommandoer, hvis konvention står i modulhovedet), `ruff` og dækningsmåling i CI, PR-skabelon, forslag til CODEOWNERS og kapitel 11.

Under arbejdet blev der fundet ét nyt sikkerhedsfund: CSV-eksporten mangler værn mod formelinjektion
([kapitel 10](10-kendte-begraensninger.md), S11).

## 9c. Fase K – review af vurderingslogikken (15.12)
En kritisk gennemgang af DPIA-logikken sammenholdt koden med GDPR art. 35, Datatilsynets liste og WP248. Den
fandt 8 svagheder i, hvordan ukendte og forkerte svar behandles (F1–F8). specs/021 retter dem én ad gangen.
Først F8: den dataansvarlige kan ikke længere beslutte "ikke sandsynligvis høj risiko", mens afgørende svar er
ukendte, og en ældre beslutning af den slags lægges ikke til grund. Dernæst F4: tegning, svindel og hvidvask er
altid profilering efter GDPR art. 4(4), og ved markedsføring, skade og HR antages profilering, når svaret mangler
(regelversion `d006b9d5d4f8`; golden master bevidst opdateret i 855 af 3012 tilfælde). Derefter F3: strafbare
forhold (art. 10) adskilles fra følsomme oplysninger efter art. 9, med nyt hjemmelsspørgsmål og krav GDPR-ART10
(regelversion `d59f0e7cbf71`). Til sidst F1: et hårdt DPIA-krav, der kun bygger på ubesvarede
spørgsmål, vises som "påkrævet, indtil spørgsmål er besvaret", og begrundelsen markerer antagelserne
(regelversion `c4d24ab1eaff`). F7: en godkendt DPIA genvurderes også, når de risici, registreringen
foreslår, ændres, og nye katalogrisici foreslås på eksisterende DPIA'er. F5/F6: DPIA-siden, -dokumentet og
risikoforslagene screener på de samme justerede svar som vurderingen, og listen over afgørende svar er udvidet med
seks svar (regelversion `f6760a3699b4`). Til sidst specs/022: alle spørgsmål er skrevet om til hverdagssprog,
fordi det er forretningen, der svarer – Legal og DPO hjælper. Lovhenvisningerne står i »Hvorfor spørger vi?«, og en
test holder princippet fremover (regelversion `df9110341bdc`; klassifikationen er materielt uændret). specs/023:
slettefristerne i art. 30-inputtet forudfyldes pr. datakategori, og ufyldte `[angiv …]` blokerer godkendelsen
(regelversion `ab06fe01099a`). specs/024: hvert krav viser, hvordan det implementeres i det system, der ejer det;
Implementeret kræver en henvisning til evidensen og Ikke relevant en begrundelse, og begge sendes til Decision Focus.
Status vedligeholdes fortsat her (model a). Opgaveoverblik pr. system og CSV-eksport på tværs af inventaret
(regelversion `682838f10137`; klassifikationen er uændret). specs/025: otte nye dokumenttyper, så alle krav, der ejes
af AI Governance, kan opfyldes her – AI-afklaring, grundlagsnotat, inputdata, medarbejderinformation og udbyderens
dokumentation (bilag IV, overensstemmelse, GPAI, misbrugsværn) (regelversion `2bd061a49784`).

## 10. Review-rapporter
Revisionen og reviewene er udført som selvstændige gennemgange af en navngiven commit, uden ændringer i repoet.
Efter hver gennemgang fulgte en afhjælpning på en separat gren med egen spec, egne tests og en
afhjælpningsrapport. Rapporterne (11 i alt, 12.–15.12.2026) opbevares **uden for repoet**, fordi repoet er
offentligt. De kan udleveres til IT-sikkerhed og revision efter aftale.

| Rapport | Grundlag (commit) | Fund | Afhjulpet i |
|---|---|---|---|
| Uafhængig revision | `a24bb62` | F-01 – F-30 | 009 (fase 0), 011 (resten) |
| Review fase 1 | `fad205a` | R2-01 – R2-31 | 011 |
| Review fase 3 | `5cf9ec6` | R3-01 – R3-10 | 012, 013 |
| Review fase 5 | `1a26638` | R4-01 – R4-09 | 014 |
| Review fase 6 | `a286a65` | R5-01 – R5-07 | 016 |
| Review af vurderingslogikken (DPIA) | `64aa987` | F1 – F8 | 021 |

Reviewene er udført af Claude (AI-model) og er **ikke** en juridisk validering. Rapporterne siger det selv.

## 11. Vidensbasens regelversioner
Regelversionen er et hash af vidensbasens normative indhold. Hver ændring står i `knowledge/CHANGELOG.md`:

| Version | Dato | Spec |
|---|---|---|
| `1366db5e1d07` | 13.12 | 013 (første version med normativ hashing og CHANGELOG) |
| `092d68bb8fc7` | 13.12 | 014 |
| `5fa795cffff2` | 14.12 | 015 |
| `2bd061a49784` | 15.12 | 025 Dokumentskabeloner (aktuel) |
| `682838f10137` | 15.12 | 024 Kravimplementering |
| `ab06fe01099a` | 15.12 | 023 Slettefrister |
| `df9110341bdc` | 15.12 | 022 Spørgsmål i hverdagssprog |
| `b5a5460ccc33` | 15.12 | Forretningsservice og ARIS-processer omformuleret |
| `f6760a3699b4` | 15.12 | 021 F5/F6 |
| `c4d24ab1eaff` | 15.12 | 021 F1 |
| `d59f0e7cbf71` | 15.12 | 021 F3 |
| `d006b9d5d4f8` | 15.12 | 021 F4 |
| `58501d3f8092` | 14.12 | 016 |

## 12. Hvad forløbet viser
- **Funktionalitet først, derefter skærpelse.** Fase A byggede bredden på fire dage. Fase B–H brugte reviews til
  at fjerne falske grønne resultater og gøre løsningen robust over tid: livscyklus, udrulning og samtidighed.
- **Hvert fund er blevet til en spec og tests.** 87 fund har givet 7 specs (009, 011–014, 016) og cirka 200 nye
  testfunktioner.
- **Regulering er holdt som data.** Ændringer i fortolkning er sket i YAML med regelversion og CHANGELOG, ikke i
  skjult kode.
- **Åbne punkter er synlige.** Krav, der ikke er verificeret, og fortolkninger, der ikke er juridisk validerede,
  er markeret som sådan i data, i UI'et og i sporbarhedsmatricen.
