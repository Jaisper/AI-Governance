# 08 – Drift

> Løsningen er ikke sat i produktion. Kapitlet beskriver, hvad den forudsætter, og hvordan den driftes.

## 1. Målarkitektur (anbefalet)
```mermaid
flowchart LR
  U[Medarbejdere] -->|HTTPS| P[Reverse proxy<br/>SSO, TLS, headere, rate limit]
  P -->|http 127.0.0.1:8000<br/>X-Remote-User| A[aigov serve<br/>uvicorn + FastAPI]
  A --> F[(SQLite-fil<br/>krypteret disk)]
  A -->|HTTPS| SN[ServiceNow]
  A -->|HTTPS, valgfri| C[Claude API]
  A --> E[exports/<br/>Decision Focus, ARIS]
  J[Planlagte job<br/>reassess, audit --verify, backup] --> F
```

**Krav til omgivelserne**
- SSO-proxyen fjerner klientens `X-Remote-User` og sætter den ud fra SSO.
- Appen kan kun nås via proxyen.
- Appen sætter selv `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options` og
  `Referrer-Policy` (specs/018). Proxyen sætter `Strict-Transport-Security` og cookies med `SameSite=Strict`.
- Sæt `AIGOV_REQUIRE_REMOTE_USER=1`, så kald uden SSO-bruger afvises.
- Scripts og andre klienter, der ændrer data via API'et, skal sende headeren `X-Requested-With: aigov` (CSRF-værn).

## 2. Installation
```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[web,agent]"       # web + valgfri Claude-assistent
cp config/settings.example.yaml config/settings.yaml   # og udfyld
aigov serve --host 127.0.0.1 --port 8000
```
- Python ≥ 3.10. CI bruger 3.12.
- I produktion bør afhængighederne låses (kap. 02 §9). Kør appen som en dedikeret, ikke-privilegeret bruger
  under en servicemanager (fx systemd).
- `aigov serve` starter én uvicorn-proces. Flere workers eller processer kan dele databasen, fordi
  skrivninger er transaktionelle (specs/014). Assistentens samtaler (pr. bruger og system) ligger dog i den
  enkelte proces' hukommelse, så proxyen skal bruge sticky sessions, eller der skal køres én proces.

## 3. Konfiguration
| Kilde | Indhold |
|---|---|
| `config/settings.yaml` (eller sti i `AIGOV_SETTINGS`) | Titel, organisation, fasttrack-referencer, `roles.dpo`, connectors (tabeller, endpoints, `mode: file/rest`), Claude-model og effort |
| Miljøvariabler | Hemmeligheder og drift (tabel nedenfor) |

Uden `settings.yaml` bruges eksempelfilen. Den indeholder **EKSEMPEL**-værdier, der skal erstattes.

| Variabel | Formål | Standard |
|---|---|---|
| `AIGOV_DB` | Sti til SQLite-databasen | `data/ai_governance.db` |
| `AIGOV_SETTINGS` | Sti til settings | `config/settings.yaml` → eksempelfil |
| `AIGOV_KNOWLEDGE_DIR` | Alternativ vidensbase (fx til test) | `knowledge/` |
| `AIGOV_REASSESS_ON_START` | `0` slår genberegning ved opstart fra | `1` |
| `AIGOV_ACTOR` | Aktør, når `X-Remote-User` mangler (bør ikke bruges i produktion) | `web` |
| `AIGOV_REQUIRE_REMOTE_USER` | `1` afviser API-kald uden `X-Remote-User` (401). Anbefales i produktion | `0` |
| `AIGOV_API_DOCS` | `1` åbner OpenAPI-dokumentationen på `/api/docs` | `0` (lukket) |
| `SERVICENOW_BASE_URL`, `SERVICENOW_USER`, `SERVICENOW_PASSWORD` / `SERVICENOW_TOKEN` | ServiceNow | – |
| `DECISION_FOCUS_BASE_URL`, `DECISION_FOCUS_TOKEN` | Decision Focus (kun `mode: rest`) | – |
| `ARIS_BASE_URL`, `ARIS_TOKEN` | ARIS (kun `mode: rest`) | – |
| `ANTHROPIC_API_KEY` | Claude (alternativt `ant auth login`) | – |

Opsætning af felter og rettigheder i målsystemerne: [integrationer.md](../integrationer.md).

**Skal udfyldes før produktion:**
- `roles.dpo`
- de rigtige fasttrack-referencer: DPIA, art. 30, DORA-aftale, TIA, overførselsgrundlag og TPA for
  platformen
- `organisation`

## 4. Kommandolinjen (`aigov`)
| Kommando | Brug i drift |
|---|---|
| `serve` | Starter webappen |
| `reassess` | Genberegner forældede vurderinger. Køres **dagligt** (anvendelsesdatoer) og efter hver udrulning af en ny vidensbase |
| `audit --verify [--anchor SEQ:HASH]` | Verificerer hash-kæden og eventuelt forankringen. Exitkode 2 ved brud. Køres dagligt og overvåges |
| `audit --head` | Udskriver seneste hændelse som `SEQ:HASH` til forankring uden for databasen |
| `audit [ID]` | Viser revisionsspor |
| `list`, `show`, `classify`, `report`, `plan` | Opslag og dossier |
| `sync <ID> --target … [--apply]`, `export` | Synkronisering og fil-eksport |
| `register ropa --out …` | Samlet art. 30-eksport |
| `new`, `intake`, `agent`, `import`, `status`, `dpia`, `doc`, `archive`, `restore` | Registrering og vedligehold |

Fælles parametre: `--db` (ellers `AIGOV_DB`) og `--actor` (ellers OS-brugernavnet).

## 5. Planlagte job (anbefalet)
| Job | Kadence | Alarm |
|---|---|---|
| `aigov reassess` | Dagligt + efter udrulning | Ved fejl |
| `aigov audit --verify --anchor <seneste forankring>` | Dagligt | Exitkode ≠ 0 → sikkerhedshændelse |
| `aigov audit --head` → SIEM/WORM | Dagligt, efter verifikationen | Ved fejl |
| Backup af databasen | Mindst dagligt | Ved fejl |
| Gendannelsestest | Kvartalsvis | – |

## 6. Backup og gendannelse
- Hele tilstanden ligger i **én SQLite-fil** (+ eventuelle filer i `exports/`).
- Tag backup med SQLite's online-backup (`sqlite3 data/ai_governance.db ".backup 'backup.db'"`), ikke med en
  filkopi under skrivning.
- Efter gendannelse: kør `aigov audit --verify` og `aigov reassess`.
- Opbevaringstiden følger virksomhedens politik for revisionsdata. Arkiverede systemer og revisionsspor slettes
  ikke af appen (kap. 02 §2).

## 7. Udrulning af en ny version
1. Læs release-noten: kodeændringer, ny regelversion (`knowledge/CHANGELOG.md`), nye spørgsmål.
2. Tag backup.
3. **Ved ændringer i vidensbasen eller godkendelseslogikken:** kør den nye version mod en kopi af
   produktionsdatabasen, og gennemgå hvilke vurderinger og godkendelser der forældes (`aigov reassess` på
   kopien). Se [vedligehold.md](../vedligehold.md).
4. Udrul koden, og genstart. Genberegningen kører ved opstart, medmindre den er slået fra.
5. Kør `aigov audit --verify`, og røgtest UI'et.
6. **Tilbagerulning:** tidligere kode + backup fra trin 2.

Databaseskemaet oprettes automatisk (`CREATE TABLE IF NOT EXISTS`). Der er endnu ingen skemamigreringer, fordi
systemdata er versionsfrie JSON-dokumenter, der valideres af pydantic ved indlæsning. Nye felter har
standardværdier.

## 8. Overvågning
- **Sundhed:** `GET /api/meta` returnerer 200, når appen kører.
- **Integritet:** `GET /api/audit/verify[?anchor=SEQ:HASH]` eller CLI'en.
- **Logs (specs/028):** tre lag, der supplerer hinanden:
  1. **Revisionssporet** – ændringer i governance-data og udtræk af data, med bruger. Hash-kædet; forankres dagligt
     (§5).
  2. **Driftsloggen** – JSON-linjer på stderr om API-kald, afvisninger og fejl, uden personoplysninger (kap. 02
     §6a). Send stderr til SIEM, og alarmér på `level=error` og på mange `http.rejected`.
  3. **SSO-proxyens adgangslog** – hvem der har tilgået hvad. Log headeren `X-Request-ID` fra svaret, så en linje
     i driftsloggen kan kobles til brugeren.

  DPO'en fastlægger opbevaringstiden for revisionssporet og adgangsloggen, fordi de indeholder medarbejderes
  bruger-id (kap. 10, D4). Driftsloggen kan opbevares efter IT's almindelige politik.
- **Kapacitet:** SQLite med busy-timeout på 30 s er dimensioneret til et lille antal samtidige brugere
  (governance-team og systemejere). Ved større belastning: skift til virksomhedens database (kræver arbejde i
  `store.py`).

## 9. Demoen
GitHub Pages-demoen udrulles automatisk ved push til `main` (kap. 07). Den kræver ingen drift. Lokalt bygges den
med `python scripts/build_pages.py --out _site && python -m http.server -d _site`.
