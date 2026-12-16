# 09 – Vedligehold fremadrettet

Løsningen har to slags indhold, der vedligeholdes forskelligt:

- **Vidensbasen** (`knowledge/`) er reguleringen som data. Den ejes af **Compliance** og ændres, når lov,
  vejledning eller fortolkning ændres.
- **Koden, driften og integrationerne** ejes af **IT**. De ændres ved nye behov, fejl, sikkerhedsopdateringer og
  ændringer i målsystemerne.

Begge dele ændres via samme proces: spec → ændring → tests → review → godkendelse → udrulning. Processen er
beskrevet i [kap. 05](05-udviklingsproces-og-claude-code.md). Den detaljerede vejledning til vidensbasen står i
[vedligehold.md](../vedligehold.md).

## 1. Ejerskab (RACI)

| Område | Ansvarlig (R) | Godkender (A) | Konsulteres (C) | Informeres (I) |
|---|---|---|---|---|
| Krav, spørgsmål, fortolkningsregler (`knowledge/`) | Compliance | Compliance-chef | Legal, DPO, IT-risiko/DORA, aktuarfunktion | Governance-team, IT |
| Verifikation af krav mod primærkilde | Legal | Legal | Compliance | Governance-team |
| Dokumentskabeloner (`knowledge/artefacts/`, `gdpr/`) | Compliance / DPO | Compliance | Legal | Systemejere |
| Dataejerskab mod målsystemer (`data_ownership.yaml`) | Governance-team | Compliance + IT-arkitektur | Ejere af ServiceNow, Decision Focus og ARIS | IT-sikkerhed |
| Kode, tests, CI | Udviklingsteam (evt. med Claude Code) | Teknisk ansvarlig | IT-sikkerhed | Compliance |
| Drift, backup, overvågning | Drift | Driftsansvarlig | IT-sikkerhed | Governance-team |
| Sikkerhed (adgang, SSO, proxy, sårbarheder) | IT-sikkerhed | CISO | Drift, udvikling | – |
| Claude-konfiguration (model, effort, aftale) | Udviklingsteam | Teknisk ansvarlig + DPO | Indkøb/leverandørstyring | Brugere |
| Brugervejledning (`docs/guide/`) | Governance-team | Governance-team | Compliance | Brugere |
| Teknisk dokumentation (`docs/teknisk/`) | Udviklingsteam | Teknisk ansvarlig | IT-sikkerhed | – |
| Constitution | Teknisk ansvarlig + Compliance | AI-komité | Legal | Alle |

## 2. Kadence

| Hvornår | Hvad | Hvem |
|---|---|---|
| Dagligt (automatisk) | `aigov reassess`, `aigov audit --verify`, backup (kap. 08) | Drift |
| Ugentligt | Dependabot-PR'er og sårbarhedsadvarsler gennemgås | Udvikling, IT-sikkerhed |
| Månedligt | Opdatering af afhængigheder og Python-patchversion. Fuld testkørsel og demo-tjek | Udvikling |
| Kvartalsvis | Gennemgang af `knowledge/regulations/timeline.yaml` (punkter med `verify: true`) og nye retningslinjer fra Kommissionen, AI-kontoret, EDPB, Datatilsynet, EBA, ESMA, EIOPA og Finanstilsynet | Compliance, Legal |
| Kvartalsvis | Krav med `unverified` eller `pending_legal_review` i [sporbarhedsmatricen](../traceability.md) gennemgås | Legal |
| Kvartalsvis | Gendannelsestest af backup | Drift |
| Halvårligt | Gennemgang af adgangsgrupper i SSO og `roles.dpo` | IT-sikkerhed, DPO |
| Årligt | Uafhængigt review (juridisk og teknisk) af den aktuelle version. Penetrationstest efter større ændringer | AI-komité bestiller |
| Årligt | Revurdering af Claude-aftale og -model (databehandleraftale, model, omkostninger) | Udvikling, DPO, indkøb |
| Ad hoc | Når en regel ændres eller en anvendelsesdato nærmer sig, fx Digital Omnibus eller AI Act-højrisiko fra 2.12.2027 | Compliance |

## 3. Ændringstyper og procedure

| # | Ændring | Hvor | Procedure | Testes af |
|---|---|---|---|---|
| 1 | **Nyt eller ændret krav** | `knowledge/regulations/*.yaml` | Tilføj som `unverified` med kildetype og anvendelsesdato. Kør `build_traceability.py`. Ved ny regelversion: linje i `CHANGELOG.md`. Legal verificerer senere | `test_knowledge`, traceability- og CHANGELOG-tests |
| 2 | **Nyt spørgsmål** | `knowledge/intake/questionnaire.yaml` | Betingelser må kun pege på tidligere spørgsmål. Skal det bruges i klassifikationen: `classification.py` + `data-model.md` + test. Skal det til et målsystem: `data_ownership.yaml`. Påkrævede spørgsmål lader beslutninger gælde foreløbigt (specs/014). Gælder det fasttrack: fast svar i profilen | `test_knowledge`, `test_operations` |
| 3 | **Fortolkningsregel** (fx ny forbudskombination) | `knowledge/rules/classification.yaml` | Som 1. Kræver Legals vurdering | `test_audit_phase0`, `test_legal_remediation` |
| 4 | **Ny eller ændret dokumenttype** | `knowledge/artefacts/*.yaml` | Se [artefacts/README](../../knowledge/artefacts/README.md): `trigger`, `satisfies`, `sections`, `outcome`, `review_months`. Afprøv mod en kopi af produktionsdatabasen, før den udrulles, så godkendte dokumenter ikke forældes unødigt (specs/016) | `test_artefacts`, `test_review_fixes` |
| 5 | **Ny fasttrack-profil** | `knowledge/intake/fasttrack.yaml` + refs i settings | Stopspørgsmål og faste svar. Klassifikationen er den samme | `test_fasttrack` |
| 6 | **Ændring i målsystem** (nyt felt i ServiceNow) | `data_ownership.yaml`, connectors | Kun eksplicit mappede felter. Opdatér [integrationer.md](../integrationer.md) | `test_integration` |
| 7 | **Ny funktion** | `src/`, `specs/NNN-…/` | Spec-driven (kap. 05). Nye ruter kun i `_ROUTES`. Opdatér `docs/guide/` ved ændret flow. Ændringer i P1–P6 ([kap. 11](11-kodegennemgang.md)) gennemgås af en anden udvikler | Nye tests + `test_demo`, `test_web` |
| 8 | **Fejlrettelse** | `src/` | Regressionstest først, derefter rettelse. Lille ændring kan nøjes med `tasks.md` i den nærmeste spec eller en ny kort spec | Ny test |
| 9 | **Sikkerhedsopdatering af afhængighed** | `pyproject.toml` / låsefil | Opdatér, kør tests og byg demoen | CI |
| 10 | **Skift af Claude-model** | `config/settings.yaml` | Kap. 03 §6. Påvirker ikke klassifikationen | Manuel afprøvning |
| 11 | **Opdatering af Pyodide** (demo) | `PYODIDE_VERSION` i `scripts/build_pages.py` | Byg og afprøv demoen i browseren | `test_demo`, manuelt |
| 12 | **Ændring af constitution** | `.specify/memory/constitution.md` | Begrundelse + versionsbump. Godkendes af AI-komitéen | – |

**Regelversion vs. kodeversion:** Regelversionen (`knowledge.rule_version()`) er et hash af vidensbasens
normative indhold. Den gemmes på hver vurdering og gør gamle vurderinger *forældede*. Kodeversionen i
`pyproject.toml` og `ai_governance.__version__` følger semantisk versionering (specs/026): MINOR ved ny
funktionalitet, PATCH ved rettelser. Hver release har en sektion i `CHANGELOG.md` i roden.

**Release:** (1) Hæv versionen i `pyproject.toml` og `src/ai_governance/__init__.py`. (2) Tilføj sektionen
`## X.Y.Z – dato` øverst i `CHANGELOG.md` med en sammenfatning på hverdagsdansk (testes). (3) Merge til `main`, og
push tagget `vX.Y.Z`. Workflowet `release.yml` kører testene og tjekker, at tagget svarer til versionen. Derefter
opretter det en GitHub-release med release notes fra `scripts/release_notes.py`. Noterne viser:
- specs i releasen;
- regelversion før og efter;
- antal ændrede vurderinger i golden master;
- berørte filer pr. gennemgangspakke P1–P10 (kap. 11), så en reviewer kan se, hvilke risikoområder der er rørt.

Kør scriptet lokalt for at se noterne før tagget: `python scripts/release_notes.py --from v0.25.0 --to HEAD --version X.Y.Z`.

## 4. Faldgruber, en ny vedligeholder skal kende
- **Redaktionelt vs. normativt:** Hjælpetekster, titler og vejledning ændrer ikke regelversionen. Betingelser,
  ids, kildetyper, datoer, kontroller, evidens, spørgsmålstekster og skabelonstruktur gør (`EDITORIAL_KEYS` i
  `knowledge.py`).
- **Godkendelser er bundet til deres grundlag.** Ændres et svar, der indgår i en godkendt DPIA eller et godkendt
  dokument, markeres godkendelsen *Skal genbekræftes*. Det er tilsigtet. Nye skabelonreferencer bevarer
  godkendelsen, hvis indholdet er det samme (`approved_values`).
- **Konservativ ved usikkerhed:** Et ubesvaret spørgsmål må aldrig give et grønt resultat (constitution III).
  Nye fakta skal have en forsigtig standard og et åbent punkt.
- **Menneskelige beslutninger** (art. 6(3), DPIA, art. 111(2), art. 49) må aldrig afledes af svar alene.
- **Skriv altid via `GovernanceService`.** Den sørger for, at klassifikation, krav og revisionsspor følges ad.
  Nye skrivninger i `store.py` skal ske i `_tx()`.
- **Én API-implementering:** Endpoint-logik og ruter hører hjemme i `web/api.py` (`_ROUTES`). `app.py` bygger
  FastAPI-ruterne derfra og tilføjer kun det, der er særligt for HTTP.
- **Golden master:** Ændrer du klassifikationen eller vidensbasen, fejler `test_golden_master.py`. Er ændringen
  bevidst, kør `python scripts/golden_master.py --update`, og forklar antallet af ændrede tilfælde i commit-beskeden.
  En ren omstrukturering må give 0 afvigelser.
- **Webfladens moduler:** Nye JS-filer lægges under `web/static/js/` og importeres med relative stier
  (`"./core.js"`). Versionen sættes på ved udlevering. Kør `node --check` og afprøv server og demo i en browser.

## 5. Overdragelse og onboarding
1. Læs constitution, `CLAUDE.md`, [kap. 01](01-loesningsbeskrivelse.md) og [kap. 04](04-udviklingsforloeb.md).
2. `pip install -e ".[dev,web]" && pytest`. Alle tests skal være grønne.
3. `aigov import examples/tae-helbredsvurdering.yaml && aigov serve`. Gå forløbet igennem med brugervejledningen.
4. Læs `classification.py` med `knowledge/rules/classification.yaml` ved siden af og derefter `lifecycle.py`.
5. Lav en lille ændring efter proceduren ovenfor, fx en ny hjælpetekst, og se, at regelversionen ikke ændres.

## 6. Kendte åbne opgaver for vedligeholdet
- **Legal:** verificér de 21 krav markeret *ikke verificeret* og de 8, der afventer juridisk vurdering, mod
  primærkilden (se [sporbarhedsmatricen](../traceability.md)).
- **Compliance/DPO:** udfyld de rigtige referencer i `config/settings.yaml`: fasttrack-dokumenter, `roles.dpo`
  og organisation.
- **Indkøb:** bekræft overførselsgrundlaget for platformleverandøren (SCC eller Data Privacy Framework).
- **Udvikling:** påkrævede spørgsmål, der ikke indgår i en konklusion, holder i dag ikke en vurdering i status
  *Afventer svar*. Det vurderes i næste review.
- **Alle:** punkterne i [kap. 10](10-kendte-begraensninger.md).

## 7. Udfasning
Skal løsningen afvikles, eksporteres dossierer (`aigov report`), registre (`aigov register`) og hele
revisionssporet (`aigov audit`), og databasen arkiveres efter opbevaringspolitikken. Målsystemerne har kun
deres mappede felter. System of record er governance-store.
