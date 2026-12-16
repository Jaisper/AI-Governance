# 01 – Løsningsbeskrivelse

## 1. Formål
AI Governance ("AI Control Tower") er ét samlet **AI-inventar** for et dansk pensionsselskab, der er et
livsforsikringsselskab under Solvens II. For hvert AI-system gør løsningen fem ting:

1. Den registrerer systemet gennem et guidet spørgeskema, en samtaleassistent eller fasttrack.
2. Den **klassificerer deterministisk** efter EU AI Act, DORA, GDPR og pensions- og forsikringsregulering:
   Solvens II, EIOPA, IDD, forsikringsaftaleloven og hvidvaskloven.
3. Den afleder de krav, der gælder, med hjemmel, kontrol og evidens. Derefter udløser og forudfylder den de
   dokumenter, der skal laves: DPIA, FRIA, art. 30-input, DORA-register, TIA, TPA, exitstrategi, kundetekster,
   outsourcing og art. 6(4).
4. Den fører et **hash-kædet revisionsspor** over alle ændringer.
5. Den sender en minimal, eksplicit mappet delmængde videre til **ServiceNow** (CMDB), **Decision Focus** (GRC) og
   **ARIS** (processer).

Løsningen er et **beslutningsstøtteværktøj**. Den regulatoriske afgørelse beregnes af regler i en versioneret
vidensbase. Afgørelser, der kræver skøn, træffes af navngivne mennesker i appen: art. 6(3), DPIA-beslutning,
art. 111(2) og art. 49.

## 2. Afgrænsning
| I scope | Uden for scope |
|---|---|
| Inventar, klassifikation, kravafledning, dokumenter, revisionsspor, dossier | Teknisk dokumentation efter AI Act bilag IV |
| Integration til ServiceNow, Decision Focus og ARIS (dry-run/fil som standard) | Overvågning af AI-modellerne selv (drift, bias, performance) |
| Brugervejledning med søgning og AI-svar | Rollebaseret adgangsstyring (forudsætter SSO, se kap. 02) |
| Browser-demo uden server (GitHub Pages) | IORP-pensionskasser (kræver ny spec) |

## 3. Kontekst og komponenter

```mermaid
flowchart LR
  subgraph Bruger
    B[Browser<br/>vanilla JS]
    CLI[aigov CLI]
  end
  subgraph Virksomhedens netværk
    P[SSO / reverse proxy<br/>TLS, X-Remote-User]
    W[FastAPI app.py]
    API[GovernanceApi api.py]
    SVC[GovernanceService]
    CL[Klassifikation<br/>+ kravafledning]
    KB[(knowledge/*.yaml<br/>vidensbase)]
    DB[(SQLite<br/>systemer + audit-kæde)]
    CON[Connectors]
  end
  B -->|HTTPS| P --> W --> API --> SVC
  CLI --> SVC
  SVC --> CL --> KB
  SVC --> DB
  API --> CON
  CON -->|REST / fil| SN[(ServiceNow)]
  CON -->|fil / REST| DF[(Decision Focus)]
  CON -->|fil / REST| AR[(ARIS)]
  API -.valgfri.-> CA[Claude API<br/>api.anthropic.com]
```

Browser-demoen på GitHub Pages kører **den samme Python-kode** i browseren via Pyodide (WebAssembly).
`demo.py` bruger samme `GovernanceApi` som serveren, og data gemmes i browserens IndexedDB. Demoen sender intet
til integrationer eller Claude.

## 4. Moduler (`src/ai_governance/`)

| Modul | Ansvar | Spec |
|---|---|---|
| `models.py` | Pydantic-modeller: spørgsmål, krav, svar, klassifikation, beslutninger, DPIA, dokumenter, AI-system | 001 |
| `knowledge.py` | Indlæser vidensbasen og beregner **regelversionen** (hash af normativt indhold, `EDITORIAL_KEYS`) | 001, 013 |
| `conditions.py` | Lille, sikker betingelsesmotor til `when`/`applies_when` i YAML (ingen `eval`) | 001 |
| `classification.py` | Deterministisk klassifikation: `classify(answers, decisions, as_of, provisional)` giver fakta, begrundelser med hjemmel, åbne punkter og issues. Opdelt i navngivne trin pr. retsområde, der deler arbejdstilstanden `_State` | 001, 009, 011–016, 019 |
| `obligations.py` | Afleder gældende krav fra fakta. Status bevares ved genberegning | 001, 011 |
| `dpia.py` | DPIA-screening i fire lag og konsekvensanalyse (art. 35(7)) | 006, 011, 013 |
| `artefacts.py` | Dokumentmotor: udløser, afsnit, forudfyldning, godkendelse, konklusion (`outcome`) | 007, 015, 016 |
| `lifecycle.py` | Godkendelsers grundlag (`approved_basis`/`approved_values`), forældede vurderinger, `reassess` | 012, 014, 016 |
| `fasttrack.py` | Fasttrack-profiler (Copilot Studio): stopspørgsmål og faste svar, samme klassifikation | 010, 014 |
| `incidents.py` | Pligter ved hændelser (AI Act art. 73/26(5), DORA, GDPR-brud) fra `knowledge/rules/incidents.yaml` | 011, 013 |
| `service.py` | Applikationslag. **Alle** ændringer går herigennem, så klassifikation, krav og revisionsspor er konsistente | 001 ff. |
| `store.py` | SQLite-store, hash-kædet audit-log, `BEGIN IMMEDIATE`-transaktioner, optimistisk samtidighed | 001, 014 |
| `mapping.py`, `sync.py` | Payloads ud fra `data_ownership.yaml`. Dry-run som standard, idempotent via payload-hash | 001 |
| `connectors/` | ServiceNow (Table API), Decision Focus og ARIS (fil som standard, REST valgfrit) | 001 |
| `views.py`, `report.py` | Visninger til web-API og Markdown-dossier | 002, 001 |
| `guide.py` | Brugervejledningen og den tekniske dokumentation: indlæsning og søgning. AI-svar kun for vejledningen, med den som eneste grundlag | 008, 017 |
| `intake/` | `engine.py` (spørgeflow), `cli_intake.py`, `agent.py` + `tools.py` (Claude-assistent) | 001 |
| `web/api.py` | **Al** endpoint-logik, transportuafhængig. Rutetabellen `_ROUTES` er den eneste liste over ruter; FastAPI og demoen bygges begge fra den | 002, 004, 019 |
| `web/app.py` | FastAPI-app: sikkerhedsmiddleware, ruter genereret fra `_ROUTES`, aktør fra `X-Remote-User`, JSON-parsing, downloads, statiske filer og ES-moduler med versionerede imports | 002, 018, 019 |
| `web/demo.py`, `static/demo.js` | Pyodide-transport til GitHub Pages-demoen | 004 |
| `web/static/` | `index.html`, `app.css` og vanilla JS i ES-moduler uden build: `app.js` (router, hændelser, opstart), `js/core.js` (html-skabelon, API-kald, tilstand), `js/labels.js` og én fil pr. skærm i `js/views/` | 002, 019 |
| `cli.py` | `aigov` med 20 underkommandoer (se [kap. 08](08-drift.md)) | 001 ff. |

## 5. Vidensbasen (`knowledge/`)
Reguleringen ligger som **data** (constitution princip IV) og ejes af Compliance.

| Fil/mappe | Indhold |
|---|---|
| `regulations/*.yaml` | 86 krav (AI Act, DORA, GDPR, pension) med hjemmel, kildetype, verifikation, anvendelsesdato, kontrol, evidens og ejer-system. Desuden kilder og tidslinje |
| `intake/questionnaire.yaml` | 74 spørgsmål med `when`-betingelser, hjælpetekst, "hvorfor", hjemmel og prefill |
| `intake/fasttrack.yaml` | Fasttrack-profiler |
| `rules/classification.yaml`, `rules/incidents.yaml` | Fortolkningsregler og hændelsesregler |
| `gdpr/` | DPIA-screening, risikokatalog og skabelon |
| `artefacts/` | 17 dokumenttyper (se [README](../../knowledge/artefacts/README.md)) |
| `mappings/data_ownership.yaml` | **Den eneste** liste over felter, der må sendes til målsystemer |
| `CHANGELOG.md` | Én linje pr. regelversion (testet) |

Status pr. 14.12.2026 ([sporbarhedsmatricen](../traceability.md)): 56 krav er verificeret i primærkilden, 21 er
ikke verificeret, og 8 afventer juridisk vurdering.

## 6. Datamodel og lagring
SQLite med tre tabeller (`store.py`):

| Tabel | Indhold |
|---|---|
| `ai_systems` | Ét JSON-dokument pr. system: svar med kilde og bekræftelse, klassifikation, krav og status, beslutninger, DPIA, dokumenter, arkivstatus. `version` bruges til optimistisk samtidighed |
| `audit_events` | Append-only: tidspunkt, system, aktør, handling, payload, `prev_hash`, `hash` (SHA-256 over kanonisk JSON) |
| `sync_state` | Pr. system og målsystem: eksternt id, hash af senest sendte payload, tidspunkt |

Fakta og datamodel er beskrevet i `specs/001/data-model.md`, `specs/003/data-model.md`,
`specs/006/data-model.md`, `specs/007/data-model.md` og `specs/011/data-model.md`.

## 7. API
JSON-API under `/api/`, 41 ruter (kontrakt: `specs/002-web-ux/contracts/api.md`). OpenAPI-beskrivelsen er på
`/api/docs`. Hovedgrupper:

| Gruppe | Ruter (udvalg) |
|---|---|
| Portefølje | `GET/POST /api/systems`, `GET /api/systems/{id}`, `POST /api/reassess`, `GET /api/meta` |
| Registrering | `PATCH …/answers`, `POST …/confirm`, `GET /api/lookup/{system}`, `POST …/prefill`, `POST …/chat`, fasttrack |
| Vurdering | `PATCH …/obligations/{req}`, `POST …/decisions/{kind}`, `GET /api/requirements`, `GET …/incident-duties` |
| DPIA og dokumenter | `GET/POST/PATCH …/dpia`, `…/dpia/status`, `…/documents/{type}` (+ `status`, `export.md/.csv`), `GET /api/documents/{type}/export.csv` |
| Integration | `GET …/integration`, `POST …/sync/{target}` (kræver `confirm`) |
| Livscyklus | `POST …/archive`, `POST …/restore` |
| Revision | `GET …/audit`, `GET …/report.md`, `GET /api/audit/verify` |
| Vejledning og dokumentation | `GET /api/guide`, `POST /api/guide/ask`, `GET /api/tech-docs`, `POST /api/tech-docs/search` |

Nye ruter tilføjes kun i `_ROUTES` i `web/api.py`; FastAPI og demoen bygges derfra (specs/019). En test sikrer, at de har de samme ruter.

## 8. Teknologi og afhængigheder
| Område | Valg |
|---|---|
| Sprog | Python ≥ 3.10 (CI: 3.12). Brugertekst på dansk, kode på engelsk |
| Kerne | `pydantic` ≥ 2.6, `PyYAML` ≥ 6.0, `requests` ≥ 2.31 |
| Web (valgfri) | `fastapi` ≥ 0.110, `uvicorn` ≥ 0.29 |
| Claude (valgfri) | `anthropic` ≥ 1.0, model `claude-opus-5-5` (konfigurerbar) |
| Test | `pytest` ≥ 8, `httpx` (FastAPI TestClient) |
| Frontend | Vanilla JS-modul, ingen build, ingen tredjepartsbiblioteker |
| Demo | Pyodide 0.27.7, selvhostet i Pages-artefaktet (ingen CDN ved runtime) |
| Database | SQLite (kan skiftes til virksomhedens database, men det kræver arbejde i `store.py`) |

Afhængighederne er angivet med minimumsversioner i `pyproject.toml`, ikke låst. Se [kap. 02](02-sikkerhed.md#9-forsyningskæde)
og [kap. 10](10-kendte-begraensninger.md).
