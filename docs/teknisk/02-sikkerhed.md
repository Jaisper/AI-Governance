# 02 – Sikkerhed

Kapitlet beskriver løsningens sikkerhedsegenskaber, som de er i koden pr. 14.12.2026. Svaghederne er beskrevet
lige så tydeligt som styrkerne. De er samlet og prioriteret i [kapitel 10](10-kendte-begraensninger.md).

## 1. Opsummering for IT-sikkerhed

| Område | Status |
|---|---|
| Autentificering | **Ikke i applikationen.** Forudsætter SSO/reverse proxy, der sætter `X-Remote-User`. Med `AIGOV_REQUIRE_REMOTE_USER=1` afvises API-kald uden bruger (401) |
| Autorisation | **Ingen rollebaseret adgangsstyring.** Alle autentificerede brugere kan alt i appen. Den eneste rollekontrol er, at en konfigureret DPO ikke kan godkende eller træffe DPIA-beslutningen |
| Transport | TLS skal termineres i proxyen. Appen lytter som standard på `127.0.0.1:8000` |
| Data i hvile | SQLite-fil uden kryptering i applikationen. Beskyttes af værtens diskkryptering og filrettigheder |
| Revisionsspor | Append-only, SHA-256-hash-kæde, verificerbar (`aigov audit --verify`). Afslører ændringer, men forhindrer dem ikke. Forankring uden for databasen (`--head`/`--anchor`) opdager en omskrevet kæde (se §6) |
| Input | Størrelsesgrænser (10.000 tegn pr. felt, 500 elementer), pydantic-validering, betingelsesmotor uden `eval` |
| Output/XSS | Al tekst escapes i frontenden (`html```-template). Markdown-visningen escaper før formatering og tillader kun `https://`-links. Content-Security-Policy tillader kun egne scripts |
| CSRF og headere | Ændrende kald kræver `X-Requested-With: aigov` og et matchende `Origin`. CSP, `nosniff`, `X-Frame-Options: DENY` og `Referrer-Policy` på alle svar (specs/018) |
| Hemmeligheder | Kun i miljøvariabler. Settings indeholder kun variabelnavne. Intet i repoet |
| Integrationer | Dry-run/fil som standard. Skrivning kræver eksplicit bekræftelse (`--apply` / `confirm`). Kun mappede felter sendes |
| Claude | Valgfri. Data, der sendes, er beskrevet i [kap. 03](03-claude-i-loesningen.md). Ingen systemdata i "Spørg vejledningen" |
| Forsyningskæde | Få afhængigheder, men ikke versionslåst. GitHub Actions er pinnet på tag, ikke SHA. Ingen automatisk sårbarhedsscanning endnu |

## 2. Aktiver og dataklassifikation

| Data | Eksempler | Følsomhed | Hvor |
|---|---|---|---|
| Registreringer af AI-systemer | Formål, leverandør, hosting, datakategorier, svar på spørgsmål | Intern / fortrolig (forretningsinformation, sårbarheder i compliance) | `ai_systems` |
| Beslutninger og godkendelser | Begrundelser, beslutningstager, DPO-rådgivning | Fortrolig (kan være juridisk rådgivning) | `ai_systems` |
| Brugeridentiteter | Login fra `X-Remote-User`, DPO-navne i `roles.dpo` | **Personoplysninger** (medarbejdere) | `audit_events.actor`, beslutninger, settings |
| Fritekst | Noter, begrundelser, dokumentafsnit | Kan utilsigtet indeholde personoplysninger | `ai_systems`, `audit_events.payload` |
| Revisionsspor | Før/efter-værdier for hver ændring og udtræk af data | Som de underliggende data | `audit_events` |
| Driftslog | Rute, status, varighed, fejltype – uden bruger og indhold | Intern | stderr → SIEM |
| Hemmeligheder | ServiceNow-, Decision Focus-, ARIS- og Claude-nøgler | Hemmelig | Kun miljøvariabler |

Løsningen behandler **ikke** kunders personoplysninger. Den beskriver AI-systemer, der gør. Fritekstfelter kan
dog misbruges. Vejledningen beder brugerne om ikke at skrive personoplysninger i spørgsmål til Claude
(`docs/guide/11-demo-server.md`).

**Sletning:** "Slet" er arkivering (specs/005). Historik og revisionsspor bevares bevidst og slettes aldrig af
appen. Medarbejderes login i revisionssporet skal derfor dækkes af virksomhedens opbevaringspolitik for
revisionslogs. Det er en beslutning for DPO'en (se kap. 10).

## 3. Trusselsbillede (STRIDE, kort)

| Trussel | Eksempel | Modforanstaltning i løsningen | Rest / krav til omgivelserne |
|---|---|---|---|
| **S**poofing | Klient sætter selv `X-Remote-User` | Valgfrit krav om headeren (`AIGOV_REQUIRE_REMOTE_USER=1`). Appen kan ikke selv se, om headeren er ægte | Proxyen **skal** fjerne indkommende `X-Remote-User` og sætte den fra SSO. Appen må kun kunne nås via proxyen |
| **T**ampering | Ændring af en godkendelse direkte i databasen | Hash-kæde + `verify`. Forankring med `--anchor` opdager en genberegnet kæde | Forankringen skal gemmes uden for databasen, fx i SIEM (§6) |
| **R**epudiation | "Det var ikke mig, der godkendte" | Aktør, tidspunkt og før/efter-værdier logges for alle ændringer | Kun så stærk som SSO-identiteten |
| **I**nformation disclosure | Læsning af hele inventaret | Ingen adgangsstyring pr. system | Adgang til appen bør begrænses til relevante grupper i SSO |
| **D**enial of service | Store kroppe, mange kald | Størrelsesgrænser (413). SQLite busy-timeout 30 s | Ingen rate limiting. Placér i proxyen |
| **E**levation of privilege | Almindelig bruger godkender DPIA eller træffer art. 6(3)-beslutning | Kun DPO-spærringen. Fire-øjne håndhæves ikke | RBAC er ikke implementeret. Procedurer skal dække det |
| CSRF | Ondsindet side poster til API'et med brugerens SSO-cookie | Ændrende kald kræver `X-Requested-With: aigov`, som en fremmed side ikke kan sætte uden CORS, og et `Origin` fra appens egen vært (specs/018). Afprøvet | `SameSite=Strict`-cookies i proxyen som ekstra lag |
| XSS | Ondsindet tekst i et svar vises for en kollega | Al output escapes. Links kun `https://` med `rel="noopener"`. CSP: kun egne scripts | – |
| Injektion | SQL eller kode via YAML/svar | Parametriserede SQL-kald. `yaml.safe_load`. Betingelser fortolkes af egen motor uden `eval` | – |
| Prompt injection | Tekst i et svar eller opslag styrer assistenten | Assistenten kan kun kalde 5 snævre værktøjer. Den kan ikke bekræfte svar, ændre klassifikation, beslutninger eller godkendelser eller synkronisere. Alle kald logges | Assistenten kan registrere forkerte svar. De har kilden `agent`/`agent_inferred` i revisionssporet (se kap. 03) |

## 4. Autentificering og identitet
- `web/app.py` bruger `X-Remote-User` som aktør. Mangler headeren, bruges `AIGOV_ACTOR` eller `"web"`, medmindre
  `AIGOV_REQUIRE_REMOTE_USER=1` er sat. Så afvises API-kaldet med 401. Det anbefales i produktion.
- Uden en korrekt konfigureret proxy kan alle udgive sig for alle. **Krav til drift:** appen bindes til
  localhost eller et lukket netværkssegment, og proxyen overskriver headeren.
- CLI'en bruger `--actor` eller OS-brugernavnet (`cli.py`). Den bør kun køres af drift på serveren.
- DPO-identiteten (specs/014 FR-4) matches på både login og navn mod `roles.dpo`. En DPO kan derfor ikke omgå
  spærringen ved at logge ind med navn i stedet for login.

## 5. Autorisation
Der er **ingen RBAC**. Beslutninger, der efter lov eller politik kræver en bestemt rolle (dataansvarlig, Legal),
registreres med beslutningstagerens navn og begrundelse, men appen kontrollerer ikke rollen.
`docs/guide/10-roller.md` siger det direkte til brugerne. Før produktion bør mindst følgende afgøres: hvem må
godkende dokumenter, træffe beslutninger, synkronisere og arkivere. Det kan løses med grupper fra SSO (se kap. 10).

## 6. Revisionsspor (constitution princip VI)
- Hver ændring skrives i samme transaktion som ændringen selv (`Store.save` → `_append_event` inden for
  `BEGIN IMMEDIATE`). Det er derfor ikke muligt at gemme en ændring uden en hændelse.
- `hash = SHA-256(kanonisk JSON af {ts, system_id, actor, action, payload, prev})`, og første `prev` er 64 nuller.
- `verify_audit_chain()` genberegner hele kæden og melder den første brudte hændelse. Den kan køres via CLI
  (`aigov audit --verify`) og API (`GET /api/audit/verify`).
- Skrivelåsen tages, **før** seneste hash læses. Kæden forbliver derfor lineær med flere processer
  (specs/014, testet i `test_operations.py`).
- **Forankring (specs/018):** Kæden alene kan ikke opdage en angriber med skriveadgang til SQLite-filen, der
  omskriver historikken og genberegner alle hashes. Derfor udskriver `aigov audit --head` seneste hændelse som
  `SEQ:HASH`. Den gemmes dagligt i et uafhængigt, append-only system (fx SIEM eller WORM-lager).
  `aigov audit --verify --anchor SEQ:HASH` (eller `GET /api/audit/verify?anchor=…`) melder fejl, hvis hændelsen
  er ændret eller væk. Det er testet med en fuldt genberegnet kæde.
- Agentens værktøjskald logges som `agent.tool.<navn>` med argumenterne og den bruger, der har samtalen.
  Selve samtaleteksten logges ikke.
- **Udtræk (specs/028):** Download af dossier, DPIA, dokumenter og CSV-eksport logges som `data.exported` med
  bruger, rute, filnavn og format – i webfladen, demoen og kommandolinjen (`report`, `dpia`, `doc`, `register`,
  `export`). Visning af skærmbilleder logges ikke.

## 6a. Driftslog (specs/028)
Revisionssporet dækker governance-data. Hvordan appen kører, logges i en separat **driftslog** (`oplog.py`):
én JSON-linje pr. hændelse på stderr, klar til SIEM.

| Hændelse | Niveau | Felter |
|---|---|---|
| `app.started` | info | version, regelversion |
| `http.request` | info (2xx/3xx), warning (4xx), error (5xx) | metode, ruteskabelon, status, varighed i ms, forespørgsels-id |
| `http.rejected` | warning | status og årsag: `csrf`, `origin` eller `sso_missing` |
| `http.error` | error | fejltype (fx `RuntimeError`) – ikke fejlbeskeden |

- **Ingen personoplysninger:** loggen indeholder ikke bruger, IP-adresse, konkret sti, query-parametre, indhold
  eller fejlbeskeder. Ruten logges som skabelon, fx `/api/systems/{system_id}`. Det er testet.
- **Kobling til adgangsloggen:** forespørgsels-id'et sendes i svaret som `X-Request-ID`, så SSO-proxyen kan logge
  det sammen med brugeren. Hvem der gjorde hvad, findes dermed ved at koble de to logge – ikke i appens egen log.
- Kun API-kald logges, ikke statiske filer. Uvicorns egen adgangslog er slået fra. Niveau: `AIGOV_LOG_LEVEL`.

## 7. Hemmeligheder og konfiguration
- `config/settings.yaml` er gitignored og indeholder kun **navne** på miljøvariabler (`base_url_env`,
  `token_env` osv.). `config/settings.example.yaml` er offentlig og indeholder kun eksempelværdier.
- Variabler: `SERVICENOW_BASE_URL`, `SERVICENOW_USER`, `SERVICENOW_PASSWORD` eller `SERVICENOW_TOKEN`,
  `DECISION_FOCUS_BASE_URL`, `DECISION_FOCUS_TOKEN`, `ARIS_BASE_URL`, `ARIS_TOKEN` og `ANTHROPIC_API_KEY`
  (eller `ant auth login`).
- `.gitignore` udelukker `.env`, `data/`, `exports/`, `dossierer/` og `config/settings.yaml`.
- Fejlbeskeder fra connectors indeholder op til 300 tegn af svaret fra målsystemet. De vises for brugeren, men
  logges ikke i revisionssporet.

## 8. Integrationer og netværk
| Retning | Mål | Protokol | Kontrol |
|---|---|---|---|
| Udgående | ServiceNow | HTTPS REST (Table API), Bearer eller Basic | Timeout 20 s, `requests` med standard-TLS-verifikation |
| Udgående | Decision Focus, ARIS | Fil-eksport som standard. REST er valgfrit | Samme `RestClient` |
| Udgående | `api.anthropic.com` | HTTPS via `anthropic`-SDK | Kun når assistenten eller AI-svar bruges |
| Indgående | Brugere | HTTPS via proxy | SSO |

- Synkronisering er **dry-run som standard** (constitution VII). Via API'et kræver den `confirm: true`, og via
  CLI'en kræver den `--apply`. Den sender kun en færdig og bekræftet registrering (specs/009).
- Kun felterne i `knowledge/mappings/data_ownership.yaml` sendes (princip V). Det testes i `test_integration.py`
  (SC-003).
- Payload-hash forhindrer gentagne skrivninger af uændrede data (idempotens, SC-005).

## 9. Forsyningskæde
- **Runtime-afhængigheder:** pydantic, PyYAML, requests, samt valgfrit fastapi, uvicorn og anthropic. Alle er
  angivet med `>=` og **ikke låst**. Anbefaling: lås versioner med hashes (fx `pip-compile --generate-hashes`) i
  produktionsbygget. Dependabot, `pip-audit` og CodeQL er slået til (specs/026).
- **Frontend:** ingen tredjepartsbiblioteker og intet build-trin.
- **Demo:** Pyodide hentes fra jsDelivr **ved build** og verificeres mod SHA-256 i `pyodide-lock.json` for
  pakkerne. Kernefilerne verificeres ikke særskilt. Ved runtime hentes intet fra CDN.
- **CI:** `actions/checkout@v4`, `setup-python@v5`, `configure-pages@v5`, `upload-pages-artifact@v3` og
  `deploy-pages@v4` er pinnet på tag. Anbefaling: pin på commit-SHA.

## 10. Browser-demoen (GitHub Pages)
- Den er offentlig, men har `noindex`. Den indeholder kun kode, vidensbase, eksempler og vejledning. Data bliver
  i brugerens browser (IndexedDB).
- Integrationer er simulerede, og Claude er slået fra. Der er ingen hemmeligheder i artefaktet.
- Risiko: brugere kan indtaste rigtige data i demoen. Data forlader ikke browseren, men demoen skal ikke bruges
  til rigtige registreringer (`docs/guide/11-demo-server.md`).
- **Repoet er offentligt.** Interne review-rapporter, prompts og personoplysninger holdes bevidst uden for repoet
  (se [kap. 05](05-udviklingsproces-og-claude-code.md)). Overvej at gøre repoet privat før produktion. Pages fra
  et privat repo kræver en betalt GitHub-plan.

## 11. Sikkerhedsfund i koden
**Rettet i specs/018** (14.12.2026):
- Assistentsamtaler er pr. bruger og system, med udløb efter 30 minutter og loft over antallet. Værktøjskald
  logges med samtalens bruger.
- Assistenten kan ikke bekræfte svar. Kun brugeren kan, med **Bekræft** eller det faste ja/nej i `aigov agent`.
- CSRF-værn på ændrende kald og sikkerhedsheadere (CSP, `nosniff`, `X-Frame-Options`, `Referrer-Policy`).
- OpenAPI-dokumentationen (`/api/docs`, `/openapi.json`) er lukket som standard (`AIGOV_API_DOCS=1` åbner).
- Valgfrit krav om SSO-bruger (`AIGOV_REQUIRE_REMOTE_USER=1`).
- Forankring af revisionssporet (`audit --head`, `--anchor`).

**Åbne:**
1. **Ingen RBAC**, og identiteten afhænger af proxyen (§4–5).
2. **Afhængigheder er ikke låst**, og der er ingen automatisk sårbarhedsscanning (§9).
3. **Ingen rate limiting** i appen (§3).
4. **Ingen struktureret applikationslog** ud over revisionssporet. Proxyens adgangslog dækker delvist.
5. **HSTS** sættes ikke af appen, fordi TLS termineres i proxyen. Proxyen skal sætte den.
