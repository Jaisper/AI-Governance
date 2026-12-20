# 06 – Test og kvalitet

## 1. Strategi
Testene er den primære kvalitetsport (constitution princip VIII):

- Hver regel i klassifikationen og hvert krav i vidensbasen skal være dækket.
- Referencescenarierne skal altid bestå.
- Review-fund bliver til regressionstests, før de lukkes.

Testene er skrevet med **pytest** og kører uden netværk. Claude API og målsystemer erstattes af falske klienter.
Hver test får sin egen SQLite-database i en midlertidig mappe (`tests/conftest.py`).

```bash
pip install -e ".[dev]"
ruff check .              # lint (specs/019)
pytest -q --cov=src/ai_governance   # 367 bestået, 1 sprunget over (≈ 15 s); grendækning 85 %, minimum 80 %
```

Testen, der springes over, kræver pakken `anthropic` (`test_guide.py`) og kører, når den er installeret.

## 2. Testsuiter

| Fil | Funktioner | Dækker |
|---|---|---|
| `test_classification.py` | 20 | Referencescenarierne (SC-002): TAE-helbredsvurdering, TAE-sagsbehandling, pensionsassistent, levetidsmodel, forbudt praksis, art. 6(3) |
| `test_intake.py` | 8 | Spørgeskema, betingelser, validering, kilder og bekræftelse |
| `test_knowledge.py` | 6 | Vidensbasens konsistens: kendte fakta, betingelser kun på tidligere spørgsmål, unikke krav-id'er, hjælpetekster, EUR-Lex-kilder |
| `test_integration.py` | 5 | Mapping, **dataminimering** (SC-003), **idempotens** (SC-005), fil-eksport |
| `test_audit_report_agent.py` | 5 | Revisionsspor, dossier, agentens værktøjer uden API-kald |
| `test_web.py` | 15 | JSON-API: flow, fejl, opslag, sync kræver `confirm`, aktør fra SSO-header, 404, **FastAPI-ruterne er præcis `_ROUTES`**, downloads, ugyldig JSON, ES-moduler med versionerede imports |
| `test_demo.py` | 6 | Transportuafhængig API og Pyodide-demo (kørt med CPython), persistens, **alle frontend-ruter findes i `_ROUTES`** |
| `test_archive.py` | 3 | Arkivering og gendannelse med bevaret historik |
| `test_dpia.py` | 17 | DPIA-screening i fire lag, udkast, statusforløb |
| `test_artefacts.py` | 21 | Dokumentmotor: udløsere, forudfyldning, godkendelse, eksport (inkl. værn mod formelinjektion, specs/020), slettefrister og ufyldte felter (specs/023) |
| `test_guide.py` | 13 | Vejledning: links, søgning, **AI-svar sender aldrig systemdata**, assets er versionerede |
| `test_audit_phase0.py` | 21 | Revisionsfund fase 0: ingen falske grønne klassifikationer; profilering ud fra anvendelsen (specs/021 F4) |
| `test_fasttrack.py` | 19 | Fasttrack: stopspørgsmål, faste svar, dækning via platformen (med »nej« til alt står kun DORA art. 8 åben, specs/027) |
| `test_legal_remediation.py` | 45 | Adversarielle grænsetilfælde for R2-01 – R2-31 |
| `test_lifecycle.py` | 30 | Godkendelser og vurderinger, der forældes, `reassess`, art. 111(2) |
| `test_gdpr_completeness.py` | 33 | Børn, brud, normativ regelversion, CHANGELOG ajour, intet fravalg af DPIA på ukendte afgørende svar, art. 9 og art. 10 adskilt, antagelser i hårde DPIA-grundlag, screening på justerede svar og komplette afgørende svar (specs/021) |
| `test_operations.py` | 27 | Samtidighed på tværs af processer, hash-kæde, migrering, DPO-identitet, størrelsesgrænser, risikokataloget i DPIA-grundlaget (specs/021) |
| `test_tia_tpa.py` | 10 | TIA og TPA kun når relevante |
| `test_review_fixes.py` | 21 | R5-01 – R5-07, herunder udrulning mod gamle godkendelser |
| `test_tech_docs.py` | 7 | Teknisk dokumentation: kapitler, links, ingen private data, søgning, API, demo, menupunkt |
| `test_security.py` | 12 | Sikkerhedsrettelser (specs/018): sessioner pr. bruger, kun mennesker bekræfter, CSRF, headere, OpenAPI, SSO-krav, forankring af revisionssporet |
| `test_question_language.py` | 4 | Spørgsmål og trinbeskrivelser i hverdagssprog: ingen lovhenvisninger eller fagudtryk i spørgsmålsteksten, højst 150 tegn, lovgrundlag bevaret (specs/022) |
| `test_implementation.py` | 7 | Kravimplementering (specs/024): vejledning for alle ejersystemer, evidens ved Implementeret og begrundelse ved Ikke relevant, bevaret ved genberegning og sendt til Decision Focus, opgaver pr. system, CSV-eksport |
| `test_document_templates.py` | 11 | Dokumentskabeloner (specs/025): alle krav, der ejes af AI Governance, har en skabelon; udløsning, relevante afsnit, godkendelse og udbyderens dokumentation |
| `test_release.py` | 6 | Releases (specs/026, 029): samme version i `pyproject.toml`, pakken og `CHANGELOG.md`; alle kildefiler hører til en gennemgangspakke; release notes og ændringslog; versioner uden tag og deres commit |
| `test_golden_master.py` | 1 | **Golden master** (specs/019): 3.012 svarkombinationer klassificeres og sammenlignes med `tests/golden/classification.json` |
| `test_logging.py` | 5 | Driftslog og udtræk (specs/028): JSON-linjer uden bruger, sti, query eller indhold; afvisninger og fejl med niveau; download i web og CLI logges i revisionssporet |
| **I alt** | **378** | 430 testtilfælde inkl. parametrisering |

## 3. Invarianttests (fanger glemte trin)
Nogle tests tjekker ikke en enkelt funktion, men at processen er overholdt:

| Invariant | Test |
|---|---|
| Hver klassifikationskonklusion har `reference` (hjemmel) | `test_classification.py`, `test_audit_phase0.py` |
| `docs/traceability.md` er ajour med vidensbasen | `test_legal_remediation.py` (genererer og sammenligner) |
| Den aktuelle regelversion står i `knowledge/CHANGELOG.md` | `test_gdpr_completeness.py` |
| Verifikation angives pr. krav og ikke i `defaults` | `test_operations.py` |
| Krav refererer kun til kendte fakta, og betingelser kun til tidligere spørgsmål | `test_knowledge.py` |
| Alle frontend-kald findes i rutetabellen (demoen virker) | `test_demo.py` |
| Links fra skærme og felter peger på eksisterende vejledningsafsnit | `test_guide.py` |
| Kun mappede felter sendes til målsystemer | `test_integration.py` |
| Hash-kæden er intakt efter samtidige skrivninger fra flere processer | `test_operations.py` |
| Klassifikationen er uændret for et fast sæt svarkombinationer (omstrukturering ændrer ikke adfærd) | `test_golden_master.py` |
| FastAPI og demoen har præcis de samme API-ruter | `test_web.py` |

## 4. Manuelle og supplerende tjek
- **Browsertjek:**
  - Ved UI-ændringer bygges Pages-demoen lokalt (`scripts/build_pages.py`).
  - Den afprøves med Playwright (Chromium) i desktop- og mobilformat. Det dækker de berørte flows og eventuelle
    konsolfejl.
  - Scripts og skærmbilleder gemmes ikke i repoet.
- **Udrulningsprober:** Ved ændringer i vidensbasen eller godkendelseslogikken genereres en database med den
  tidligere version. Derefter køres `reassess` med den nye kode, og det kontrolleres, hvilke godkendelser der
  bevares eller forældes, og at revisionssporet er intakt. Det blev gjort i specs/014 og 016.
- **Reviews:** se [kap. 05 §4](05-udviklingsproces-og-claude-code.md#4-review--og-afhjælpningscyklus).

## 5. Huller (anbefalet at lukke)
| Hul | Anbefaling |
|---|---|
| ~~Ingen måling af kodedækning~~ **Lukket i specs/019:** `pytest --cov` i CI, minimum 80 % grendækning | – |
| ~~Ingen linter~~ **Lukket i specs/019:** `ruff check` i CI. Formatter og typetjek mangler stadig | `ruff format` ved en passende lejlighed; eventuelt `mypy` på `src/` |
| ~~Browser-tests køres kun manuelt~~ **Lukket i specs/026:** `scripts/smoke_ui.cjs` gennemgår alle skærme for referencescenarierne i Chromium i CI, herunder hurtige skift og statusdialogen. Den kører mod serveren, ikke Pages-demoen (Pyodide) | Eventuelt også røgtest af den byggede demo |
| ~~Ingen sikkerhedsscanning~~ **Lukket i specs/026:** `pip-audit` i CI, Dependabot (pip og Actions, ugentligt) og CodeQL (Python og JavaScript) | Secret scanning med push protection slås til under repoets indstillinger |
| Ingen test mod rigtige ServiceNow-, Decision Focus- eller ARIS-instanser | Integrationstest i et testmiljø før produktion |
| Ingen evaluering af assistentens samtaler | Et lille evalueringssæt over referencescenarierne |
| Ingen belastningstest | Test med det forventede antal samtidige brugere. SQLite er dimensioneret til et lille antal |
