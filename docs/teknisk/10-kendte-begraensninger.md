# 10 – Kendte begrænsninger og anbefalinger før produktion

Samlet og prioriteret liste. Punkter, der er rettet, står overstreget med henvisning til spec'en. **P1** skal være løst før produktion. **P2** bør være løst før eller kort efter.
**P3** er forbedringer. Henvisningerne peger på det kapitel, der beskriver punktet.

## Sikkerhed og adgang
| # | Pri. | Begrænsning | Anbefaling | Kap. |
|---|---|---|---|---|
| S1 | P1 | Ingen autentificering i appen. Identiteten kommer fra `X-Remote-User`. *Delvist afhjulpet (specs/018): `AIGOV_REQUIRE_REMOTE_USER=1` afviser kald uden bruger* | SSO-proxy, der overskriver headeren. Appen kan kun nås via proxyen | 02 §4, 08 §1 |
| S2 | P1 | Ingen rollebaseret adgangsstyring. Alle kan godkende, beslutte, synkronisere og arkivere | RBAC via SSO-grupper: systemejer, governance, Compliance/Legal, dataansvarlig, DPO, læser | 02 §5 |
| S3 | ~~P1~~ | ~~Assistentsessioner deles pr. system: historik på tværs af brugere, forkert aktør på værktøjskald, ingen udløb~~ **Rettet i specs/018** | – | 02 §11 |
| S4 | ~~P2~~ | ~~Hash-kæden er ikke forankret eksternt~~ **Rettet i specs/018** | – | 02 §6 |
| S5 | ~~P2~~ | ~~CSRF på kald uden krop. Ingen sikkerhedsheadere~~ **Rettet i specs/018** | – | 02 §3 |
| S6 | ~~P2~~ | ~~`/api/docs` er åben~~ **Rettet i specs/018** | – | 02 §11 |
| S7 | P2 | Afhængigheder er ikke låst. Actions er pinnet på tag. *Delvist afhjulpet (specs/026): Dependabot, `pip-audit` og CodeQL* | Låsefil med hashes, SHA-pinning, secret scanning | 02 §9, 07 §3 |
| S8 | ~~P2~~ | ~~`confirm_answers` kan kaldes af modellen uden en brugerhandling~~ **Rettet i specs/018** | – | 03 §5 |
| S9 | P2 | Ingen rate limiting | I proxyen | 02 §3 |
| S10 | ~~P3~~ | ~~Ingen struktureret applikationslog~~ **Rettet i specs/028:** JSON-driftslog uden personoplysninger og udtræk i revisionssporet. Kobling til SIEM og proxyens adgangslog er en driftsopgave | – | 08 §8 |
| S11 | ~~P2~~ | ~~CSV-eksporten (udløste dokumenter og samlet register, fx art. 30) beskytter ikke mod formelinjektion~~ **Rettet i specs/020:** celler, der begynder med `=`, `+`, `-`, `@`, tabulator eller vognretur, får et foranstillet `'` i CSV og ved kopiering til regneark | – | 11 §3 |

## Data og compliance
| # | Pri. | Begrænsning | Anbefaling | Kap. |
|---|---|---|---|---|
| D1 | P1 | Vidensbasen er ikke juridisk valideret: 21 krav ikke verificeret, 8 afventer vurdering | Legal gennemgår mod primærkilden. Status opdateres i YAML | 09 §6 |
| D2 | P1 | Ingen databehandleraftale eller vurdering for Claude API | DPA, datalokation, TIA-vurdering og registrering af løsningen selv i inventaret | 03 §4 |
| D3 | P1 | Settings indeholder EKSEMPEL-værdier | Udfyld fasttrack-referencer, `roles.dpo` og organisation | 08 §3 |
| D4 | P2 | Medarbejderes login gemmes permanent i revisionssporet | DPO fastlægger opbevaringstid for revisionsdata | 02 §2 |
| D5 | P2 | Fritekstfelter kan indeholde personoplysninger | Vejledning til brugerne + periodisk stikprøve | 02 §2 |
| D6 | P3 | Påkrævede spørgsmål uden for en konklusion holder ikke status *Afventer svar* | Vurderes i næste review | 09 §6 |

## Kvalitet og udvikling
| # | Pri. | Begrænsning | Anbefaling | Kap. |
|---|---|---|---|---|
| Q1 | P1 | Koden er AI-genereret og ikke kodereviewet linje for linje af et menneske | Menneskelig gennemgang af de sikkerhedskritiske moduler + penetrationstest | 05 §5.3 |
| Q2 | P1 | Integrationerne er ikke testet mod rigtige instanser | Integrationstest i testmiljøer for ServiceNow, Decision Focus og ARIS | 06 §5 |
| Q3 | P2 | Ingen branch protection eller CODEOWNERS. Godkendelse sikres kun af processen | Kræv PR + review. `knowledge/` → Compliance | 07 §3 |
| Q4 | ~~P2~~ | ~~Ingen automatiserede browsertests i CI~~ **Rettet i specs/026:** browser-røgtest i CI (specs/019: dækning, `ruff`, JS-syntakstjek) | – | 06 §5 |
| Q5 | P2 | Ingen licens. Repoet er offentligt | Afklar licens og synlighed med Legal | 05 §5.3, 07 §3 |
| Q6 | ~~P3~~ | ~~Kodeversionen bruges ikke~~ **Rettet i specs/026:** semantisk versionering, `CHANGELOG.md` og release notes med regelversion og gennemgangspakker | – | 09 §3 |
| Q7 | P3 | Ingen evaluering af assistentens samtaler | Lille evalueringssæt over referencescenarierne | 03 §5 |

## Drift og skalering
| # | Pri. | Begrænsning | Anbefaling | Kap. |
|---|---|---|---|---|
| O1 | P2 | SQLite er dimensioneret til et lille antal brugere. Ingen kryptering i appen | Krypteret disk. Ved vækst: virksomhedens database | 08 §8 |
| O2 | P2 | Ingen planlagte job sat op | `reassess`, `audit --verify`, backup og gendannelsestest | 08 §5 |
| O3 | P3 | Ingen skemamigreringer | Indfør migreringsværktøj, hvis tabelstrukturen ændres | 08 §7 |

## Hvad løsningen bevidst ikke gør
- Den træffer ikke juridiske afgørelser. Den beregner regler og registrerer menneskers beslutninger.
- Den overvåger ikke AI-modellernes adfærd i drift (bias, drift, performance).
- Den erstatter ikke teknisk dokumentation efter AI Act bilag IV.
