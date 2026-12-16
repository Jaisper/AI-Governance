# 12 – Styring af kodeændringer

Kapitlet svarer på et konkret spørgsmål: **Er der styr på kodeændringerne, når en AI skriver koden?** Det er skrevet
til kolleger uden for udviklingsarbejdet og samler, hvad der står mere detaljeret i kapitel 05, 06, 07 og 11.

## 1. Kort svar
AI'en (Claude Code) skriver koden, men den kan ikke ændre løsningen ubemærket. Hver ændring:

- starter med en skriftlig beskrivelse af, hvad og hvorfor (en *spec*)
- skal bestå over 400 automatiske tests, herunder en sammenligning af 3.012 vurderinger med et gemt facit
- kontrolleres igen automatisk på GitHub, og den testes nu også i en rigtig browser og for sikkerhedsfejl
- kommer kun ind i løsningen, når opdragsgiveren udtrykkeligt har sagt ja
- kan spores til den session og den spec, den kom fra.

Det, der mangler, er en **menneskelig udvikler**, der har gennemgået koden, og at GitHub **håndhæver**
godkendelsen. I dag sikres godkendelsen af processen. Det skal på plads før produktion (afsnit 5).

## 2. Sådan forløber en ændring
```mermaid
flowchart LR
  O[Ønske eller fund] --> S[Spec: hvad og hvorfor<br/>plan og opgaver]
  S --> K[Kode og tests]
  K --> L[Lokale kontroller:<br/>tests, golden master,<br/>lint, browsertjek]
  L --> G{Opdragsgiver<br/>godkender}
  G -->|ja| B[Commit på egen gren]
  B --> CI[GitHub: tests, browser-<br/>røgtest, sikkerhedsscanning]
  CI --> M[Merge til main<br/>efter nyt ja]
  M --> D[Demo opdateres,<br/>kun hvis testene er grønne]
```

1. **Spec først.** Hver ændring får en mappe i `specs/` med baggrund, krav, plan og opgaver. Planen kontrolleres mod
   projektets otte principper (constitution), fx at regler ligger som data, og at vurderinger er konservative.
2. **Regler er data, ikke kode.** Lovkrav og fortolkninger ligger i vidensbasen (YAML) med lovhenvisning og
   markering af, om de er tjekket mod primærkilden. En regelændring kan derfor læses af Compliance uden at læse kode.
3. **Tests skrives sammen med koden.** Hvert fund fra et review bliver til en test, så fejlen ikke kommer igen.
4. **Godkendelse to gange.** Opdragsgiveren godkender både commit og merge til `main` hver for sig. Et automatisk
   tjek i udviklingsmiljøet har flere gange stoppet en commit, indtil godkendelsen forelå.
5. **Release med versionsnummer.** Når en eller flere specs er på `main`, tagges en version. GitHub laver release
   notes, der viser ændringerne grupperet efter risikoområde, så man ikke skal læse alle filer for at se, hvad der
   er rørt (kap. 09 §3). Fremover laves desuden mindre commits pr. opgave i en spec.

## 3. Værn mod fejl og uhensigtsmæssigheder

| Værn | Hvad det fanger | Hvor |
|---|---|---|
| **Golden master** | Enhver ændring i en vurdering. 3.012 kombinationer af svar klassificeres og sammenlignes med et gemt facit. Ændres én vurdering, fejler testen, og ændringen skal begrundes | `tests/test_golden_master.py` |
| **Regressionstests** (422 tests) | At kendte fejl og grænsetilfælde opfører sig rigtigt – fx at en DPIA aldrig fravælges på et ubesvaret afgørende spørgsmål | `tests/` |
| **Invarianttests** | Glemte trin: sporbarhedsmatricen er ajour, en ny regelversion er forklaret i CHANGELOG, alle krav har et sted at blive opfyldt, spørgsmål er i hverdagssprog, nye API-ruter findes i både app og demo | `tests/` |
| **Kodedækning** | Kode, der ikke testes. Mindst 80 % – klassifikationen ligger på 99 % | CI |
| **Lint** (ruff) | Fejltyper og ubrugt kode | CI |
| **Browser-røgtest** | At skærmene virker i en rigtig browser uden fejl for hvert referencescenarie | `scripts/smoke_ui.cjs`, CI |
| **CodeQL** | Kendte sikkerhedsmønstre i Python og JavaScript (fx injektion) | `.github/workflows/codeql.yml` |
| **pip-audit og Dependabot** | Kendte sårbarheder i biblioteker, og forslag til opdateringer | CI, `.github/dependabot.yml` |
| **Regelversion på hver vurdering** | At en vurdering lavet under gamle regler bliver brugt ubemærket. Ændres reglerne, markeres vurderingerne som forældede og genberegnes | `knowledge/CHANGELOG.md`, `aigov reassess` |
| **Hash-kædet revisionsspor** | Ændringer i historikken over vurderinger og beslutninger | `store.py` |
| **Releases med release notes** | At ændringer spredt over mange filer bliver uoverskuelige. Hver release har et versionsnummer og en sammenfatning i `CHANGELOG.md`. Release notes grupperer de ændrede filer efter risikoområde (P1–P10, kap. 11) og viser, om regler eller vurderinger er ændret | `CHANGELOG.md`, `.github/workflows/release.yml` |
| **Review-runder** | Logiske og juridiske fejl, som tests ikke fanger, fx DPIA-logikken (8 fund) og vurderingslogikken | Kap. 04 og 05 |

### Eksempler på, hvad værnene har fanget
- **Golden master** viste 1.110 afvigelser, da spørgsmålene blev skrevet om til hverdagssprog (specs/022). En analyse
  på de samme svar viste, at ingen vurdering var ændret materielt – kun begrundelserne, der citerer spørgsmålene.
  Ændringen blev derfor godkendt bevidst og forklaret i stedet for at gå igennem ubemærket.
- **Testene** viste, at en skabelon med `[angiv …]` ville tælle som udfyldt (specs/023). Det blev rettet, så et
  dokument ikke kan godkendes med tomme felter.
- **Browser-røgtesten** fandt, da den blev skrevet, en fejl i webfladen: Skiftede man hurtigt mellem to AI-systemer,
  kunne en skærm vise »Noget gik galt«. Fejlen er rettet og bliver nu testet ved hver ændring (specs/026).

## 4. Hvad AI'en ikke må
Det står i arbejdsinstruksen (`CLAUDE.md`) og constitution, som indlæses i hver session:

- committe eller merge uden udtrykkelig godkendelse
- ændre tests eller CI for at få grønt i stedet for at rette fejlen
- lægge regler i koden i stedet for i vidensbasen
- ændre en vurdering uden at golden master viser det og ændringen forklares
- lægge persondata, prompts eller review-rapporter i det offentlige repo.

## 5. Hvad der ikke er på plads – og bør være det før produktion

| Mangel | Betydning | Forslag | Hvem |
|---|---|---|---|
| Ingen menneskelig kodegennemgang | Alle commits er skrevet af AI og godkendt af opdragsgiveren, men ingen udvikler har læst koden linje for linje | Gennemgå de sikkerhedskritiske pakker P1–P6 i [kap. 11](11-kodegennemgang.md), og udfyld godkendelseslogen | Udviklingsorganisationen |
| `main` er ikke beskyttet på GitHub | Godkendelsen håndhæves af processen, ikke af GitHub | Branch protection: kræv pull request, grøn CI og mindst én menneskelig godkendelse, forbyd force-push ([kap. 07](07-github-og-ci-cd.md)) | Repo-administrator |
| Ingen CODEOWNERS | De rigtige godkender ikke automatisk de rigtige filer | Aktivér `.github/CODEOWNERS.example`: Compliance for vidensbasen, IT-sikkerhed for lagring, HTTP-lag og integration | Repo-administrator |
| Reviews er udført af AI | De erstatter ikke juridisk validering eller en uafhængig sikkerhedstest | Legal/DPO validerer vidensbasen; ekstern sikkerhedstest ([kap. 10](10-kendte-begraensninger.md)) | Legal, DPO, IT-sikkerhed |
| Ingen test mod de rigtige målsystemer | Integrationerne er testet mod attrapper | Test mod ServiceNow, Decision Focus og ARIS i et testmiljø | IT |

Når branch protection og CODEOWNERS er slået til, gælder de samme regler for AI og for mennesker: ingen ændring
kommer på `main` uden en pull request, grøn CI og en godkendelse fra den, der ejer området.
