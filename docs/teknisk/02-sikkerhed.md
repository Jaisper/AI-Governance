# 02 – Sikkerhed

Kapitlet beskriver løsningens sikkerhedsegenskaber, som de er i koden pr. 14.12.2026. Svaghederne er beskrevet
lige så tydeligt som styrkerne. De er samlet og prioriteret i [kapitel 10](10-kendte-begraensninger.md).

## 1. Opsummering for IT-sikkerhed

| Område | Status |
|---|---|
| Autentificering | **Ikke i applikationen.** Forudsætter SSO/reverse proxy, der sætter `X-Remote-User` |
| Autorisation | **Ingen rollebaseret adgangsstyring.** Alle autentificerede brugere kan alt i appen. Den eneste rollekontrol er, at en konfigureret DPO ikke kan godkende eller træffe DPIA-beslutningen |
| Transport | TLS skal termineres i proxyen. Appen lytter som standard på `127.0.0.1:8000` |
| Data i hvile | SQLite-fil uden kryptering i applikationen. Beskyttes af værtens diskkryptering og filrettigheder |
| Revisionsspor | Append-only, SHA-256-hash-kæde, verificerbar (`aigov audit --verify`). Afslører ændringer, men forhindrer dem ikke (se §6) |
| Input | Størrelsesgrænser (10.000 tegn pr. felt, 500 elementer), pydantic-validering, betingelsesmotor uden `eval` |
| Output/XSS | Al tekst escapes i frontenden (`html```-template). Markdown-visningen escaper før formatering og tillader kun `https://`-links |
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
| Revisionsspor | Før/efter-værdier for hver ændring | Som de underliggende data | `audit_events` |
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
| **S**poofing | Klient sætter selv `X-Remote-User` | Ingen i appen | Proxyen **skal** fjerne indkommende `X-Remote-User` og sætte den fra SSO. Appen må kun kunne nås via proxyen |
| **T**ampering | Ændring af en godkendelse direkte i databasen | Hash-kæde + `verify` | Den, der har skriveadgang til filen, kan genberegne hele kæden. Kræver forankring (§6) |
| **R**epudiation | "Det var ikke mig, der godkendte" | Aktør, tidspunkt og før/efter-værdier logges for alle ændringer | Kun så stærk som SSO-identiteten |
| **I**nformation disclosure | Læsning af hele inventaret | Ingen adgangsstyring pr. system | Adgang til appen bør begrænses til relevante grupper i SSO |
| **D**enial of service | Store kroppe, mange kald | Størrelsesgrænser (413). SQLite busy-timeout 30 s | Ingen rate limiting. Placér i proxyen |
| **E**levation of privilege | Almindelig bruger godkender DPIA eller træffer art. 6(3)-beslutning | Kun DPO-spærringen. Fire-øjne håndhæves ikke | RBAC er ikke implementeret. Procedurer skal dække det |
| CSRF | Ondsindet side poster til API'et med brugerens SSO-cookie | JSON-kroppe kræver `application/json`, så formularer og `text/plain` afvises med 422. Det er afprøvet | Kald **uden krop** (fx `POST /api/systems`, `POST /api/reassess`) kan udløses cross-site. Proxyen bør kræve `SameSite=Strict`-cookies eller tjekke `Origin` |
| XSS | Ondsindet tekst i et svar vises for en kollega | Al output escapes. Links kun `https://` med `rel="noopener"` | Content-Security-Policy anbefales i proxyen |
| Injektion | SQL eller kode via YAML/svar | Parametriserede SQL-kald. `yaml.safe_load`. Betingelser fortolkes af egen motor uden `eval` | – |
| Prompt injection | Tekst i et svar eller opslag styrer assistenten | Assistenten kan kun kalde 6 snævre værktøjer. Den kan ikke ændre klassifikation, beslutninger, godkendelser eller synkronisere. Alle kald logges | Assistenten kan registrere forkerte svar. De vises som svar med kilde og skal bekræftes (se kap. 03) |

## 4. Autentificering og identitet
- `web/app.py` bruger `X-Remote-User` som aktør. Mangler headeren, bruges `AIGOV_ACTOR` eller `"web"`.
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
- **Grænse:** Kæden er ikke forankret uden for databasen. En angriber med skriveadgang til SQLite-filen kan
  omskrive historikken og genberegne alle hashes. Anbefaling: eksportér periodisk den seneste hash til et
  uafhængigt, append-only system (fx SIEM eller WORM-lager) og sammenlign ved verifikation.
- Agentens værktøjskald logges som `agent.tool.<navn>` med argumenterne. Selve samtaleteksten logges ikke.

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
  produktionsbygget, og slå Dependabot/`pip-audit` til.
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

## 11. Kendte sikkerhedsfund i koden (åbne)
1. **Ingen RBAC**, og identiteten afhænger helt af proxyen (§4–5).
2. **Assistentsessioner deles pr. system, ikke pr. bruger** (`web/api.py`, `self.sessions[system_id]`):
   bruger B fortsætter bruger A's samtale og ser dens historik, værktøjskald logges med den aktør, der startede
   sessionen, og sessionerne ligger i hukommelsen uden udløb. Bør rettes før produktion: nøgle
   `(system_id, actor)`, udløb og aktør pr. kald.
3. **Hash-kæden er ikke forankret eksternt** (§6).
4. **CSRF på kald uden krop** (§3).
5. **Ingen sikkerhedsheadere** (CSP, HSTS, X-Frame-Options) fra appen. De sættes i proxyen.
6. **OpenAPI-dokumentation er åben** på `/api/docs`. Den bør lukkes i produktion eller kun gives til drift.
7. **Afhængigheder er ikke låst**, og der er ingen automatisk sårbarhedsscanning (§9).
8. **Ingen applikationslogning** ud over revisionssporet (fx fejl og adgangsforsøg). Proxyens adgangslog dækker
   delvist.
