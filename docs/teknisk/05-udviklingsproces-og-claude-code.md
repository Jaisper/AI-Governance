# 05 – Udviklingsproces og Claude Code

Kapitlet beskriver, **hvordan** løsningen er udviklet: processen, styringen og brugen af Claude Code som
udviklingsværktøj. Det beskriver også, hvordan udviklingsorganisationen kan arbejde videre på samme måde.

## 1. Roller i udviklingen

| Rolle | Hvem | Ansvar |
|---|---|---|
| Produktejer / forretning | Opdragsgiver (menneske) | Mål og prioritering. **Godkender hver commit og hver merge til `main`** |
| Udvikler | Claude Code (Claude, AI-model) i Anthropics cloud-miljø | Specs, kode, tests, dokumentation, reviews og afhjælpningsrapporter |
| Reviewer | Claude i separate review-runder | Uafhængig gennemgang af en navngiven commit uden ændringer i repoet |
| Compliance/Legal/DPO | *Ikke inddraget endnu* | Skal verificere vidensbasen og fortolkningerne før produktion |

Alle commits (58 pr. 16.12.2026) er skrevet af Claude Code. Hver commit har trailerne `Co-Authored-By: Claude …` og
`Claude-Session: <link>`, så den kan spores til den session, der lavede den. Ingen commit eller merge er
sket uden opdragsgiverens udtrykkelige godkendelse i sessionen. En samlet, ikke-teknisk oversigt over styringen
står i [kap. 12](12-styring-af-kodeaendringer.md).

## 2. Spec-driven udvikling
Projektet følger GitHub Spec Kit-strukturen.

1. **Constitution** (`.specify/memory/constitution.md`, version 1.1.0) har otte principper, der går forud for alt.
   Ændringer kræver begrundelse og versionsbump.
2. **Pr. feature** findes en mappe `specs/NNN-navn/`:
   - `spec.md`: baggrund, brugerhistorier, krav (FR-n) og succeskriterier
   - `plan.md`: tilgang og **Constitution Check**, hvor hvert princip vurderes
   - `tasks.md`: opgaver, der markeres `[X]`, når de er færdige
   - eventuelt `data-model.md`, `research.md` og `contracts/`
3. Der skrives ikke kode, før spec og plan findes.
4. Implementeringen sker task for task. Tests skrives sammen med koden.

`CLAUDE.md` i roden er den arbejdsinstruks, Claude Code læser i hver session. Den indeholder proces, regler og
struktur. Den er bevidst kort og henviser til constitution og specs. Ændres processen, opdateres `CLAUDE.md`.

### Definition of Done (praktiseret)
- [ ] Spec, plan (med Constitution Check) og tasks findes, og alle tasks er `[X]`.
- [ ] `ruff check .` og `pytest` er grønne lokalt. Golden master er uændret, eller ændringen er bevidst og forklaret
      (`scripts/golden_master.py`, specs/019).
- [ ] Ændres vidensbasen: `scripts/build_traceability.py` er kørt, og ved ny regelversion er der en linje i
      `knowledge/CHANGELOG.md`. Begge dele testes.
- [ ] Nye fakta i `classification.py` er beskrevet i en `data-model.md`.
- [ ] Nye API-ruter er tilføjet i `_ROUTES` (FastAPI og demoen bygges derfra). Det testes.
- [ ] `docs/guide/` er opdateret, hvis brugerflowet er ændret.
- [ ] UI-ændringer er afprøvet i en rigtig browser (Playwright) uden konsolfejl. Røgtesten `scripts/smoke_ui.cjs`
      kører desuden i CI (specs/026).
- [ ] Opdragsgiveren har godkendt commit og merge.
- [ ] CI (tests, browser-røgtest, afhængighedsscanning) og CodeQL er grønne, og Pages-udrulningen er gennemført.

## 3. Arbejdsgang pr. ændring
```mermaid
flowchart LR
  R[Ønske eller review-fund] --> S[spec.md + plan.md + tasks.md]
  S --> I[Implementering + tests]
  I --> T[pytest + traceability + CHANGELOG]
  T --> U[Browsertjek af demo]
  U --> RP[Afhjælpningsrapport<br/>uden for repo]
  RP --> G{Godkendelse<br/>fra opdragsgiver}
  G -->|ja| C[Commit på claude/...-gren]
  C --> M[Fast-forward merge til main]
  M --> CI[CI + Pages]
```

- **Grene:** `claude/<emne>-<spec>` (fx `claude/review-fixes-016`). De pushes til GitHub, før de merges.
- **Merge:** Der laves kun fast-forward. Det sikres, at `main` er forfader til grenen, og derefter køres
  `git merge --ff-only`. Historikken er derfor lineær, og der er ingen merge-commits.
- **Commit-beskeder:** emne på én linje med spec-henvisning og punktopstilling af ændringerne. Ældre commits er
  på dansk, nyere på engelsk.

## 4. Review- og afhjælpningscyklus
Kvalitetssikringen ud over tests er sket i **review-runder** (se [kap. 04](04-udviklingsforloeb.md)). En
runde forløber sådan:

1. **Review** af en navngiven commit. Der ændres intet i repoet. Påstande afprøves med probe-scripts i en
   midlertidig mappe uden for repoet, fx ved at sammenligne databaser før og efter en udrulning.
2. **Rapport** med fund (id, alvorlighed, bevis, anbefaling), gemt uden for repoet.
3. **Opdragsgiveren beslutter**, om og hvornår der afhjælpes.
4. **Afhjælpning** som ny spec. Hvert fund bliver krav og regressionstests (fx `test_review_fixes.py` for R5).
5. **Afhjælpningsrapport** til opdragsgiveren. Derefter commit og merge efter godkendelse.

Reviewene har været både juridiske (fortolkning af AI Act, GDPR, DORA og dansk ret mod primærkilder) og
tekniske (samtidighed, udrulning, falske grønne resultater). De er udført af en AI-model og **erstatter ikke**
juridisk validering eller en uafhængig sikkerhedsgennemgang.

## 5. Claude Code som udviklingsværktøj

### 5.1 Miljø
- Claude Code kører i **Anthropics cloud-miljø** (claude.ai/code) i en isoleret, midlertidig container med
  en kopi af repoet. Containeren nedlægges efter brug. Alt, der skal bevares, ligger i git.
- **Netværket er begrænset** til en tilladelsesliste: GitHub, pakkeregistre (PyPI, npm) samt udvalgte
  myndigheds- og kildesider, fx EUR-Lex, Datatilsynet, EDPB, EIOPA, Finanstilsynet og Retsinformation.
  Primærkilder kan dermed læses, mens andre værter er blokeret.
- GitHub-adgang sker via sessionens egne legitimationsoplysninger. Der ligger ingen tokens i repoet.

### 5.2 Styring og kontroller
| Kontrol | Hvordan |
|---|---|
| Menneskelig godkendelse af ændringer | Claude Code må ikke committe eller merge uden udtrykkelig godkendelse. En stop-hook minder om ucommittede ændringer, men udløser ikke selv commits |
| Arbejdsinstruks | `CLAUDE.md` + constitution læses i hver session |
| Tests som port | `pytest` køres før hver commit. CI kører igen ved push |
| Sporbarhed | Hver commit linker til sin session (`Claude-Session`). Specs dokumenterer hvorfor |
| Fortrolighed | Repoet er offentligt. Review-rapporter, prompts og personoplysninger holdes uden for repoet. Brugerens identitet sendes ikke til eksterne tjenester |
| Kilder | Juridiske påstande verificeres mod primærkilder, når de kan nås. Ellers markeres kravet `unverified` |
| Afgrænsning | Claude Code bygger ikke genveje uden om testene og ændrer ikke CI for at få grønt |

### 5.3 Hvad det betyder for udviklingsorganisationen
- **Koden er AI-genereret og menneskeligt godkendt pr. commit, men ikke kodereviewet linje for linje af et
  menneske.** Før produktion bør organisationen gennemføre:
  - en menneskelig kodegennemgang af de sikkerhedskritiske dele: `store.py`, `web/app.py`, `web/api.py`,
    `service.py`, `lifecycle.py`, connectors og `intake/agent.py`
  - en sikkerhedstest (se [kap. 10](10-kendte-begraensninger.md)).
- **Kodestil:** lille kodebase (cirka 8.100 linjer Python og JS), få afhængigheder, ingen build-trin, dansk
  brugertekst og engelske identifikatorer. `ruff check` kører i CI (specs/019); en formatter mangler.
- **Ophavsret og licens:** Repoet har ingen `LICENSE`-fil. Det afklares med Legal, før koden deles eller
  genbruges.

## 6. Videreudvikling med Claude Code
Organisationen kan fortsætte med samme metode:

1. Start en Claude Code-session på repoet (cloud eller lokalt). `CLAUDE.md` indlæses automatisk.
2. Beskriv ønsket eller fundet. Bed om en spec først (næste ledige nummer fremgår af `specs/`).
3. Gennemgå spec og plan, før der kodes.
4. Lad Claude implementere og køre tests. Afprøv UI'et i demoen.
5. Gennemgå diffen (`git diff main...`), og godkend commit og merge eksplicit.
6. Bed om et selvstændigt review af den nye commit ved større ændringer.

Ved lokal kørsel kan `.claude/settings.json` bruges til at begrænse tilladelser, fx ingen `git push` uden
godkendelse. Repoet indeholder ikke en sådan fil endnu.

Alternativt kan almindelige udviklere arbejde i repoet uden Claude. Proces, tests og invarianter er de samme.
