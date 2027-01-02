# AI Governance – AI Control Tower

> **Arkiveret version 0.28.1 (20. december 2026).** Dette repo bevarer den version, der blev demonstreret og
> gennemgået før jul, så kommentarer fra gennemgangen kan holdes op mod præcis den version. Demo:
> **https://jaisper.github.io/AI-Governance/**. Videreudviklingen sker i
> [AI-Governance-NEW](https://github.com/Jaisper/AI-Governance-NEW) (demo: https://jaisper.github.io/AI-Governance-NEW/).

AI-governance til et **dansk pensionsselskab**: ét samlet AI-inventar, der klassificerer hvert
AI-system efter **EU AI Act, DORA, GDPR** og pensions-/forsikringsregulering (Solvens II, EIOPA's
AI-opinion, IDD, forsikringsaftaleloven, hvidvaskloven), afleder de gældende krav og indlejrer de
relevante data i:

| System | Rolle | Får |
|---|---|---|
| **ServiceNow** (ITSM) | CMDB, change, hændelser | AI-CI med risikoklasse, DORA-kritikalitet, relation til forretningsservice |
| **Decision Focus** (GRC) | Risici, kontroller, compliance | Aktiv + én kravvurdering pr. gældende krav |
| **ARIS** (processer) | Procesmodeller | Anvendelsessystemtype, proceslinks, påkrævede kontrolpunkter |
| **Governance-store** (denne løsning) | System of record | Alt øvrigt: svar, begrundelser, dossier, revisionsspor |

Hvad der sendes hvorhen, styres udelukkende af [`knowledge/mappings/data_ownership.yaml`](knowledge/mappings/data_ownership.yaml).

## Brugervejledning
[**docs/guide/**](docs/guide/README.md) – fra registrering til dossier, roller, dokumenter, FAQ og ordliste.
I appen under **Brugervejledning** med indholdsfortegnelse, søgning, links fra hver skærm og **Spørg vejledningen**:
et kort svar fra Claude, der kun bygger på vejledningen og henviser til afsnittene (kun i serverinstallationen –
i demoen virker søgningen).

## Spec-driven
Projektet følger [GitHub Spec Kit](https://github.com/github/spec-kit)-strukturen:

- [`.specify/memory/constitution.md`](.specify/memory/constitution.md) – ufravigelige principper
- [`specs/001-ai-governance-intake/`](specs/001-ai-governance-intake/) – kerne: spec, plan, research, datamodel, kontrakter, tasks
- [`specs/002-web-ux/`](specs/002-web-ux/) – webbrugerflade og API
- [`specs/003-pensionsselskab/`](specs/003-pensionsselskab/) – tilpasning til pensionsselskab
- [`specs/004-pages-demo/`](specs/004-pages-demo/) – browser-demo på GitHub Pages
- [`specs/005-arkivering/`](specs/005-arkivering/) – slet/arkivér med bevaret revisionsspor
- [`specs/006-dpia/`](specs/006-dpia/) – DPIA-screening og konsekvensanalyse
- [`specs/007-dokumenter/`](specs/007-dokumenter/) – dokumentmotor: FRIA, art. 30-input, DORA-register og exit, kundetekster, outsourcing, art. 6(4)
- [`specs/008-brugervejledning/`](specs/008-brugervejledning/) – samlet brugervejledning med søgning og "Spørg vejledningen" (Claude)
- [`specs/015-tia-tpa/`](specs/015-tia-tpa/) – TIA (tredjelandsoverførsel) og leverandørvurdering (TPA), kun når de er relevante
- [`specs/016-review-fixes/`](specs/016-review-fixes/) – udrulningssikre godkendelser, konservative overførselssvar, strukturerede konklusioner og art. 49-beslutning
- [`specs/017-teknisk-dokumentation/`](specs/017-teknisk-dokumentation/) – teknisk dokumentation til IT-sikkerhed og udviklingsorganisationen
- [`specs/018-sikkerhedsrettelser/`](specs/018-sikkerhedsrettelser/) – assistentsamtaler pr. bruger, kun mennesker bekræfter svar, CSRF-værn, sikkerhedsheadere, lukket OpenAPI, krav om SSO-bruger og forankring af revisionssporet
- [`specs/019-kodegennemgang/`](specs/019-kodegennemgang/) – klar til formel kodegennemgang: golden master, klassifikationen i navngivne trin, én rutetabel, webfladen i ES-moduler, docstrings, lint og dækning i CI ([kapitel 11](docs/teknisk/11-kodegennemgang.md))
- [`specs/020-csv-formelinjektion/`](specs/020-csv-formelinjektion/) – CSV-eksport og kopiering til regneark neutraliserer celler, der ligner formler (fund S11)
- [`specs/021-dpia-logik/`](specs/021-dpia-logik/) – skærpet DPIA-logik efter review af vurderingerne (F1–F8; F2 afventer DPO)
- [`specs/022-forstaaelige-spoergsmaal/`](specs/022-forstaaelige-spoergsmaal/) – spørgsmål i hverdagssprog til forretningen; lovhenvisninger i »Hvorfor spørger vi?«
- [`specs/023-slettefrister/`](specs/023-slettefrister/) – forudfyldt skabelon til slettefrister pr. datakategori i art. 30-inputtet
- [`specs/024-kravimplementering/`](specs/024-kravimplementering/) – vejledning i at implementere hvert krav i det system, der ejer det; evidens ved Implementeret, begrundelse ved Ikke relevant, opgaver pr. system og CSV-eksport
- [`specs/025-dokumentskabeloner/`](specs/025-dokumentskabeloner/) – skabeloner for krav, der opfyldes i løsningen: AI-afklaring, grundlagsnotat, inputdata, medarbejderinformation og udbyderens dokumentation (bilag IV, overensstemmelse, GPAI, misbrugsværn)
- [`specs/026-aendringskontrol/`](specs/026-aendringskontrol/) – styring af AI-skrevne kodeændringer: browser-røgtest og sikkerhedsscanning i CI, rettelse af hurtige skift i webfladen og en redegørelse til kolleger ([kap. 12](docs/teknisk/12-styring-af-kodeaendringer.md))
- [`specs/027-platformsdaekning/`](specs/027-platformsdaekning/) – fasttrack-agenter får kun ét krav, der er deres eget (registrering i CMDB). Øvrige DORA-, GDPR- og AI-krav dækkes af platformen eller virksomheden
- [`specs/028-logning/`](specs/028-logning/) – driftslog til SIEM uden personoplysninger, og udtræk af data i revisionssporet
- [`specs/029-automatiske-releases/`](specs/029-automatiske-releases/) – tag og GitHub-release oprettes automatisk, når en ny version når `main`

Ny funktionalitet starter med en ny `specs/NNN-…/spec.md` – se [CLAUDE.md](CLAUDE.md).

## Kom i gang
```bash
pip install -e ".[dev]"            # + ".[agent]" for Claude-agenten
pytest

aigov import examples/tae-helbredsvurdering.yaml  # referencescenarie
aigov list
aigov classify <ID>                            # klassifikation med begrundelser
aigov report <ID> --out dossierer/<ID>.md      # samlet dossier
aigov plan <ID>                                # hvad sendes til hvert målsystem
aigov sync <ID> --target decision_focus --apply
aigov audit --verify                           # verificér revisionssporet
aigov archive <ID> --reason "Dublet"           # slet = arkivér (historikken bevares); aigov restore <ID>
aigov dpia <ID> [--create] [--out dpia.md]       # DPIA-screening, opret udkast, eksportér
aigov doc <ID> [TYPE] [--create] [--csv] [--out f]  # udløste dokumenter: oversigt, opret, eksportér
aigov register ropa --out fortegnelse.csv        # alle art. 30-linjer til Excel-fortegnelsen
```

### Webbrugerflade
```bash
pip install -e ".[web]"
aigov serve            # http://127.0.0.1:8000
```
Flowet følger governance-processen: **Registrering → Vurdering → Integration → Dossier**.
Hvert spørgsmål viser hvilke reguleringer det påvirker og hvilke systemer svaret lander i, og panelet
"Regulatorisk billede" opdateres for hvert svar. Se [skærmbilleder](docs/skaermbilleder/).

**Fasttrack** (specs/010): agenter, som medarbejdere selv bygger i Copilot Studio, registreres på 3-5 minutter
med otte stopspørgsmål. "Nej" til alle udfylder resten med forsigtige svar; "ja" eller "ved ikke" sender agenten
til den fulde registrering. Klassifikationen er den samme – fasttracket forkorter kun registreringen.
Profilerne ligger i `knowledge/intake/fasttrack.yaml`.

| Inventar | Registrering |
|---|---|
| ![](docs/skaermbilleder/1-inventar.png) | ![](docs/skaermbilleder/2-registrering.png) |
| **Vurdering** | **Integration** |
| ![](docs/skaermbilleder/3-vurdering.png) | ![](docs/skaermbilleder/4-integration.png) |

### Demo i browseren (GitHub Pages)
**https://jaisper.github.io/AI-Governance/** – virker også på iPad. Den samme Python-kode (regler, vidensbase,
revisionsspor) kører i browseren via [Pyodide](https://pyodide.org); data gemmes kun lokalt i browseren.
Integrationerne er simulerede (intet sendes), og Claude-assistenten er slået fra. Udrulles automatisk af
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) ved push til `main`. Lokalt:
`python scripts/build_pages.py --out _site && python -m http.server -d _site`.

Autentificering forventes løst af SSO/reverse proxy, som sætter `X-Remote-User` (bruges som aktør i revisionssporet).

### Intake
- `aigov intake [--prefill]` – regelbaseret guidet spørgeskema (ingen LLM).
- `aigov agent` (eller ✦ Assistent i webfladen) – samtaleagent på Claude (Opus 5.5). Henter først kendte data fra ServiceNow/ARIS/Decision
  Focus, beder brugeren bekræfte, og spørger kun om det relevante. Kræver `ant auth login` eller `ANTHROPIC_API_KEY`.

Agenten **træffer ikke** den regulatoriske afgørelse – klassifikationen er deterministisk (`classification.py`)
og hver konklusion har hjemmel.

## Pension: hvad vurderes særligt
| Anvendelse | Typisk udfald |
|---|---|
| Helbredsvurdering ved tegning af død/TAE/kritisk sygdom/sundhed | **Højrisiko** (bilag III 5(c)), FRIA, DPIA, fair pricing, FAL § 3 a, aktuarfunktion |
| Tegning kun af ren opsparing | Ikke bilag III |
| TAE-/sundhedssagsbehandling | Ikke bilag III – men DPIA, helbredsdata (art. 9), begrundelse og menneskelig vurdering af afslag |
| Pensionsrådgivning/-chat | Begrænset risiko (art. 50) + IDD (behov/egnethed, POG) |
| Levetids-/hensættelsesmodel | AI Act minimal – men aktuarfunktion, datakvalitet (Solvens II art. 48/82), ORSA, modelrisiko |
| Alle AI-systemer | Solvens II-governance (art. 41); EIOPA's udtalelse om AI-governance for systemer i forsikringens værdikæde, der ikke er forbudte eller højrisiko |

**Konservativ klassifikation (specs/009):** Risikovurdering ved tegning af liv-/sundhedsforsikring og HR er i sig
selv profilering, så art. 6(3)-undtagelsen kan ikke bruges; undtagelsen kræver desuden leverandørens art. 6(4)-
dokumentation, når selskabet kun er idriftsætter. Anvendelsen krydstjekkes mod forbuddene i art. 5, og ubesvarede
spørgsmål giver aldrig et grønt resultat (risikoklassen er "ikke fastlagt", personoplysninger og art. 22 antages, og
synkronisering kræver en færdig registrering). Fortolkningerne ligger i
[`knowledge/rules/classification.yaml`](knowledge/rules/classification.yaml) og er bedste faglige vurdering – ikke
juridisk valideret.

**Juridisk afhjælpning (specs/011):** Hvert krav har kildetype (EU-ret, dansk ret, tilsynspraksis, intern politik),
verifikationsstatus og anvendelsesdato, så fremtidige krav (fx højrisiko fra 2.12.2027) og overgangsregler (art.
111(2)) adskilles fra gældende. Art. 6(3)-undtagelsen og den dataansvarliges DPIA-beslutning træffes af mennesker
og bortfalder, hvis grundlaget ændres. Modstridende svar blokerer godkendelser og synkronisering. Hver vurdering
har dato, regelversion og status. Sporbarhedsmatricen [`docs/traceability.md`](docs/traceability.md) genereres af
`scripts/build_traceability.py`. Løsningen er et beslutningsstøtteværktøj – ikke en juridisk valideret platform.

**Livscyklus (specs/012):** Godkendelser af DPIA og dokumenter er bundet til deres grundlag og markeres *Skal
genbekræftes*, når svarene ændres. Vurderinger markeres *Forældede*, når regelversionen ændres eller en
anvendelsesdato indtræder, og genberegnes med `aigov reassess` (og ved serverstart). Overgangsreglen i art. 111(2)
kræver faktisk ibrugtagning og Legals bekræftelse.

**GDPR-fuldstændighed (specs/013):** Børn under 18 er sårbare registrerede (WP248) og indgår i udbyderens
risikostyring (AI Act art. 9(9)). Krav om oplysningspligt (art. 13-14), privacy by design (art. 25),
behandlingssikkerhed (art. 32) og brud (art. 33-34) – brud er også et parallelt hændelsesspor (72 timer).
Regelversionen afspejler kun normative ændringer og er beskrevet i [`knowledge/CHANGELOG.md`](knowledge/CHANGELOG.md).
Fravalg af en formodet DPIA kræver begrundelse pr. kriterium.

**Drift (specs/014):** Skrivninger er transaktionelle, så audit-kæden holder med flere processer, og samtidige
ændringer afvises. Verifikation angives pr. krav (nye krav er *ikke kontrolleret*). Nye påkrævede spørgsmål lader
trufne beslutninger og godkendelser gælde foreløbigt, og fasttrack-systemer får profilens nye faste svar. DPO'er
konfigureres (`roles.dpo`). Vurderingen viser, hvad der skal ske ved en hændelse (AI Act, DORA, GDPR).

**DPIA:** Hvert system screenes i fire lag: GDPR art. 35(3), Datatilsynets liste efter art. 35(4), EDPB's ni
kriterier (to eller flere ⇒ DPIA formodes påkrævet; ellers den dataansvarliges dokumenterede beslutning) og intern
politik (fx højrisiko-AI).
Er en DPIA påkrævet, kan et udkast oprettes med indholdet fra art. 35(7) – forudfyldt fra registreringen og med
foreslåede risici – og føres gennem DPO-vurdering til godkendelse (se [`knowledge/gdpr/`](knowledge/gdpr/)).

**Udløste dokumenter:** Klassifikationen udløser desuden de dokumenter, der skal udarbejdes, og forudfylder dem fra
registreringen og DPIA'en. Typerne er defineret i YAML ([`knowledge/artefacts/`](knowledge/artefacts/)) – udløser,
afsnit, forudfyldning, godkendelse og det krav, dokumentet opfylder – så Compliance kan vedligeholde dem:

| Dokument | Udløses af | Format |
|---|---|---|
| FRIA (AI Act art. 27) | Højrisiko 5(b)/5(c) som idriftsætter | Dokument, genbruger DPIA'en (art. 27(4)) |
| Input til art. 30-fortegnelsen | Personoplysninger | Linje til jeres Excel-fortegnelse (kopiér/CSV, samlet eksport) |
| DORA-informationsregister (ITS 2024/2956) | Ekstern IKT-leverandør | Registerlinje |
| TIA (GDPR art. 46, Schrems II) | Overførsel til tredjeland uden tilstrækkelighedsafgørelse | Dokument (EDPB's seks trin) |
| Leverandørvurdering/TPA (DORA art. 28(4)) | Ekstern IKT- eller AI-leverandør | Dokument |
| Exitstrategi (DORA art. 28(8)) | Leverandør + kritisk/vigtig funktion | Dokument |
| Kundetekster (AI Act art. 50/86, GDPR art. 13-14/22) | Chat, genereret indhold, afgørelser | Dokument med betingede afsnit |
| Outsourcing og underretning (Solvens II art. 49) | Leverandør + kritisk/vigtig funktion | Dokument |
| Undtagelse fra højrisiko (AI Act art. 6(4)) | Art. 6(3)-undtagelse anvendt | Dokument |

Godkendelse sætter det tilknyttede krav til implementeret (når alle dokumenter for kravet er godkendt); Decision Focus
får status og id – indholdet bliver i governance-store. Teknisk dokumentation (bilag IV) håndteres separat.

Alle spørgsmål har en hjælpetekst (hvordan man svarer), en begrundelse under "Hvorfor spørger vi?" med hjemmel og – hvor det giver mening – forklaringer til svarmulighederne. De ligger i `knowledge/intake/questionnaire.yaml` (`help`, `why`, `reference`, `option_help`) og bruges også af assistenten.

Uafklarede svar behandles konservativt (fx uoplyste dækninger ⇒ 5(c); uafklaret arvelig information ⇒ kritisk FAL § 3 a-krav).
Referencescenarierne ligger i [`examples/`](examples/).

## Konfiguration
Kopiér `config/settings.example.yaml` til `config/settings.yaml`. Hemmeligheder via miljøvariabler:
`SERVICENOW_BASE_URL`, `SERVICENOW_USER`/`SERVICENOW_PASSWORD` eller `SERVICENOW_TOKEN`,
`DECISION_FOCUS_BASE_URL`/`DECISION_FOCUS_TOKEN`, `ARIS_BASE_URL`/`ARIS_TOKEN`.
Decision Focus og ARIS kører som standard med fil-eksport – se [docs/integrationer.md](docs/integrationer.md).

## Dokumentation
- [**Teknisk dokumentation**](docs/teknisk/README.md) – løsning, sikkerhed, Claude, udviklingsforløb, proces, test, GitHub/CI, drift, vedligehold og kendte begrænsninger (til IT-sikkerhed og udviklingsorganisationen)
- [Arkitektur](docs/arkitektur.md)
- [Integrationer](docs/integrationer.md)
- [Vedligehold af vidensbasen](docs/vedligehold.md)

> Vidensbasen er et fagligt udgangspunkt og skal reviewes af Compliance/Legal før produktionsbrug.
> Anvendelsesdatoer markeret `verify: true` (fx AI Act-højrisiko ift. Digital Omnibus) skal bekræftes løbende.
