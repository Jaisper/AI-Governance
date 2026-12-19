# 11 – Formel kodegennemgang

Dette kapitel er en vejledning til den udvikler, der skal gennemgå og godkende koden formelt. Det beskriver,
hvordan koden er gjort klar til gennemgang (specs/019), hvilke værktøjer der beviser hvad, og hvordan gennemgangen
kan deles i pakker i risikorækkefølge. Til sidst er der en godkendelseslog, som udfyldes undervejs.

En godkendelse betyder: koden gør det, specs og dokumentation siger, invarianterne i §4 holder, og der er ikke
fundet fejl, der ikke er rettet eller registreret som kendte begrænsninger i [kapitel 10](10-kendte-begraensninger.md).
Den juridiske validering af vidensbasen er en separat opgave for Legal/Compliance og ikke en del af kodegennemgangen.

## 1. Hvad er gjort for at gøre koden gennemgåelig

| Tiltag | Hvor | Hvad det giver reviewer |
|---|---|---|
| **Golden master** for klassifikationen | `scripts/golden_master.py`, `tests/golden/classification.json`, `tests/test_golden_master.py` | Bevis for, at en omstrukturering ikke ændrer resultatet: 3.012 svarkombinationer (referencescenarier, varianter af dem og tilfældige svar; med og uden beslutninger; tre vurderingsdatoer) klassificeres og sammenlignes med et gemt fingeraftryk. Dækker 95 % af grenene i `classification.py` |
| **`classify()` i navngivne trin** | `classification.py` | Én funktion pr. retligt trin (anvendelsesområde, roller, bilag III, art. 6(3), art. 5, risikoklasse, art. 111(2), DORA, GDPR, sektorregler, styringsniveau) med docstring og retsgrundlag. Afhængighederne mellem trinene er erklæret ét sted (`_State`) |
| **Én rutetabel** | `web/api.py` (`_ROUTES`), `web/app.py` | API'et er defineret ét sted. FastAPI og browser-demoen bygges begge fra tabellen; en test sikrer, at de er ens |
| **Webfladen i ES-moduler** | `web/static/app.js`, `web/static/js/`, `web/assets.py` | 16 moduler på 35–250 linjer i stedet for én fil på 1.950 linjer. Ingen build; imports versioneres ved udlevering (cache-busting) |
| **Docstrings og "hvorfor"-kommentarer** | Alle moduler i `src/` | Modulhoveder, docstrings på offentlige funktioner og kommentarer ved invarianter (transaktioner, hashkæde, konservative antagelser) |
| **Ruff, dækningsmåling og JS-syntakstjek i CI** | `pyproject.toml`, `.github/workflows/ci.yml` | Lint (pyflakes, pycodestyle, bugbear) og grendækning med minimum 80 % (aktuelt 85 %; klassifikationen 99 %) |
| **PR-skabelon** | `.github/pull_request_template.md` | Fast tjekliste for fremtidige ændringer |

Omstruktureringen er lavet i separate commits (én pr. tiltag), så hver kan gennemgås for sig med `git show`.

## 2. Kom i gang

```bash
pip install -e ".[dev,web]"
ruff check .                                  # lint
pytest -q --cov=src/ai_governance --cov-report=term-missing   # alle tests med dækning
python scripts/golden_master.py               # "0 af 3012 tilfælde afviger"
python -c "from ai_governance import knowledge; print(knowledge.rule_version())"   # regelversion
aigov serve                                   # webfladen på http://127.0.0.1:8000
```

Golden master-filen må kun opdateres (`python scripts/golden_master.py --update`), når reglerne bevidst ændres. I så
fald skal antallet af ændrede tilfælde fremgå af commit-beskeden og kunne forklares. En opdatering uden forklaring er
et fund.

## 3. Gennemgangspakker i risikorækkefølge

Pakkerne er ordnet efter, hvor meget en fejl vil koste. Linjetal er inklusive kommentarer.

| # | Pakke | Filer | Linjer | Risiko | Fokus |
|---|---|---|---|---|---|
| P1 | **Revisionsspor og lagring** | `store.py` | 250 | Kritisk | Transaktioner (`_tx`), hashkæden og forankringen, optimistisk samtidighed. Ingen UPDATE/DELETE på `audit_events` |
| P2 | **HTTP-laget og sikkerhed** | `web/app.py`, `web/api.py` (`check_size`, sessioner, rutetabel), `config.py`, `oplog.py` (driftslog) | 720 | Kritisk | CSRF, sikkerhedsheadere, SSO-krav, størrelsesgrænser, brugeridentitet (`X-Remote-User`), assistentsessioner pr. bruger, downloads |
| P3 | **Klassifikationen** | `classification.py`, `conditions.py`, `knowledge.py` (regelversion), `intake/engine.py`, `knowledge/rules/classification.yaml` | 1.030 | Høj | Hvert trin mod sit retsgrundlag; konservative antagelser ved manglende svar; at hver konklusion har `reference`. Golden master beviser kun uændret adfærd – ikke at adfærden er rigtig |
| P4 | **Applikationslaget og livscyklus** | `service.py`, `lifecycle.py`, `obligations.py`, `implementation.py` | 1.115 | Høj | Alle ændringer går gennem `GovernanceService`; beslutninger og godkendelser er bundet til deres grundlag og bortfalder, når det ændres; separation (fx DPO må ikke godkende egen vurdering) |
| P5 | **Claude i løsningen** | `intake/agent.py`, `intake/tools.py`, `guide.py` | 590 | Høj | Hvilke data sendes til Claude ([kapitel 03](03-claude-i-loesningen.md)); værktøjerne kan ikke bekræfte svar eller træffe beslutninger; værktøjskald logges |
| P6 | **Integration** | `mapping.py`, `sync.py`, `connectors/`, `knowledge/mappings/data_ownership.yaml` | 590 | Høj | Kun felter fra mappingen sendes; sync blokeres ved ufærdig, modstridende eller forældet vurdering; idempotens via hash; hemmeligheder kun fra miljøvariabler |
| P7 | **Dokumenter** | `dpia.py`, `artefacts.py`, `incidents.py`, `fasttrack.py` | 790 | Middel | Status-flows, udløsere, forudfyldning, eksport. CSV-eksporten neutraliserer formler (`_safe_cell`, specs/020; kap. 10, S11) |
| P8 | **Visning og rapport** | `views.py`, `report.py`, `models.py` | 640 | Middel | At visningen afspejler data uden at ændre dem; datamodellen |
| P9 | **Webfladen** | `web/static/app.js`, `web/static/js/` | 2.040 | Middel | Al tekst escapes via `html```; `raw()` bruges kun på allerede escapet indhold (fx `md()`); ingen inline-scripts (CSP); CSRF-headeren i `api()` |
| P10 | **CLI, demo og scripts** | `cli.py`, `intake/cli_intake.py`, `web/demo.py`, `scripts/` | 920 | Lav | Samme service-lag som webfladen; demoen sender ikke data ud af browseren |

Testene, der dækker hver pakke, fremgår af [kapitel 06](06-test-og-kvalitet.md). En anbefalet arbejdsgang pr.
pakke: læs modulhovedet og docstrings → læs testene → læs koden → kør testene med dækning for modulet
(`pytest --cov=src/ai_governance --cov-report=term-missing tests/`) → notér fund i loggen (§6).

## 4. Invarianter, der skal holde

Disse egenskaber bærer løsningens troværdighed. Hver er testet; reviewer bør bekræfte, at koden ikke har veje uden om.

| Invariant | Hvor | Test |
|---|---|---|
| Hver ændring af et system skriver præcis én hændelse i revisionssporet i samme transaktion | `Store.save`, `Store._tx` | `test_operations.py`, `test_web.py` |
| Revisionssporet kan verificeres, og omskrivning opdages med en forankring | `Store.verify_audit_chain` | `test_security.py` |
| Samme svar, beslutninger, dato og vidensbase giver samme klassifikation | `classification.classify` | `test_golden_master.py` |
| Hver konklusion har en hjemmel | `_State.setf` (`reference`) | `test_classification.py` |
| Manglende svar giver aldrig et bedre resultat end "ved ikke" | trinene i `classification.py` | `test_review_fixes.py`, `test_legal_remediation.py` |
| Kun et menneske bekræfter svar og træffer beslutninger | `service.py`, `intake/tools.py` | `test_security.py`, `test_audit_report_agent.py` |
| Beslutninger og godkendelser bortfalder, når grundlaget ændres | `lifecycle.py`, `_State.holds` | `test_lifecycle.py` |
| Kun felter i `data_ownership.yaml` sendes til målsystemer | `mapping.resolve` | `test_integration.py` |
| Ændrende API-kald kræver CSRF-header; svar har sikkerhedsheadere | `web/app.py` | `test_security.py` |
| FastAPI og demoen har samme ruter | `_ROUTES` | `test_web.py`, `test_demo.py` |

## 5. Tjekliste pr. modul

Gælder for hvert modul i pakken:

- [ ] Modulhovedet beskriver ansvar og afgrænsning, og koden holder sig til det.
- [ ] Offentlige funktioner har docstrings, der passer med koden.
- [ ] Input fra brugere, YAML og eksterne systemer valideres, før det bruges.
- [ ] Fejl giver en forståelig besked og efterlader ikke halve ændringer (transaktion eller validering før ændring).
- [ ] Ingen hemmeligheder, personoplysninger eller prompts i koden eller loggen ud over det, der er beskrevet.
- [ ] Brugertekst er dansk, kode engelsk (CLAUDE.md).
- [ ] Testene dækker de vigtige grene; dækningsrapporten viser ingen kritiske, utestede grene.
- [ ] Fund er registreret i loggen med alvorlighed og opfølgning.

Særligt for P3 (klassifikationen): hvert trin i `classification.py` holdes op mod den hjemmel, dets docstring og
begrundelser nævner, og mod fortolkningen i `specs/011-legal-remediation/` og `knowledge/rules/classification.yaml`.

## 6. Godkendelseslog

Udfyldes af reviewer. Én linje pr. pakke; fund registreres med id (fx `CR-P1-01`) og alvorlighed (kritisk, høj,
middel, lav). Godkendelsen gælder den angivne commit.

| Pakke | Commit | Reviewer | Dato | Fund (id, alvorlighed) | Status |
|---|---|---|---|---|---|
| P1 Revisionsspor og lagring | | | | | Ikke påbegyndt |
| P2 HTTP-laget og sikkerhed | | | | | Ikke påbegyndt |
| P3 Klassifikationen | | | | | Ikke påbegyndt |
| P4 Applikationslaget og livscyklus | | | | | Ikke påbegyndt |
| P5 Claude i løsningen | | | | | Ikke påbegyndt |
| P6 Integration | | | | | Ikke påbegyndt |
| P7 Dokumenter | | | | | Ikke påbegyndt |
| P8 Visning og rapport | | | | | Ikke påbegyndt |
| P9 Webfladen | | | | | Ikke påbegyndt |
| P10 CLI, demo og scripts | | | | | Ikke påbegyndt |

## 7. Fremtidige ændringer

- Alle ændringer går via pull request med [skabelonen](../../.github/pull_request_template.md), og CI skal være grøn.
- Brug CODEOWNERS, så de rigtige godkender de rigtige filer. Et forslag ligger i
  [`.github/CODEOWNERS.example`](../../.github/CODEOWNERS.example); omdøb den til `CODEOWNERS` og indsæt de rigtige
  GitHub-brugere eller teams. Kræv godkendelse fra kodeejere i branch protection ([kapitel 07](07-github-og-ci-cd.md)).
- Ændringer i P1–P6 bør gennemgås af en udvikler, der ikke har skrevet ændringen. Ændringer i vidensbasen kræver
  desuden Compliance ([kapitel 09](09-vedligehold.md)).
