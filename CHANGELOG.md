# Ændringslog – AI Governance

Én sektion pr. release. Versionen står i `pyproject.toml` og `src/ai_governance/__init__.py`. Når en ny version
når `main`, opretter GitHub selv tagget `vX.Y.Z` og en release med automatiske release notes (`scripts/release_tags.py`
og `scripts/release_notes.py`). De viser specs, regelversion, ændrede vurderinger i golden master og berørte filer
grupperet efter gennemgangspakkerne P1–P10 ([kap. 11](docs/teknisk/11-kodegennemgang.md)).

Ændringer i regler og krav står desuden pr. regelversion i [`knowledge/CHANGELOG.md`](knowledge/CHANGELOG.md).

**Versionering:** MINOR hæves ved ny funktionalitet (typisk én eller flere specs), PATCH ved rettelser uden ny
funktionalitet. MAJOR forbeholdes produktionssættelse (1.0.0) og brud på datamodel eller API.

## 0.28.1 – 2026-12-20
Automatiske releases ([specs/029](specs/029-automatiske-releases/spec.md)).

- **Ændret:** Tag og GitHub-release oprettes automatisk, når en ny version når `main`. Ingen skal længere tagge
  manuelt. Versioner uden tag oprettes bagud på den commit, der satte versionen – første gang 0.25.0–0.28.0.
- Regler og vurderinger er uændrede (golden master 0 af 3.012).

## 0.28.0 – 2026-12-19
Logning ([specs/028](specs/028-logning/spec.md)).

- **Tilføjet:** Driftslog som JSON-linjer til SIEM: API-kald, afviste kald og fejl med rute, status og varighed –
  uden bruger, indhold eller fejlbeskeder. Hvert svar har et `X-Request-ID`, så loggen kan kobles til SSO-proxyens
  adgangslog.
- **Tilføjet:** Download af dossier, DPIA, dokumenter og CSV-eksport logges i revisionssporet som `data.exported`
  – i webfladen og via kommandolinjen.
- Regler og vurderinger er uændrede (golden master 0 af 3.012).

## 0.27.0 – 2026-12-16
Fasttrack uden støj ([specs/027](specs/027-platformsdaekning/spec.md)).

- **Ændret:** En Copilot Studio-agent med »nej« til alle stopspørgsmål fik 11 åbne krav (DORA, GDPR art. 28,
  AI-politik, AI-færdigheder og sprogmodeller), som ingen kunne løse for den enkelte agent. De dækkes nu af platformen
  eller virksomheden med henvisning, ligesom DPIA og fortegnelse. Kun registreringen i CMDB (DORA art. 8) står åben.
- Klassifikationen er uændret (golden master 0 af 3.012). Ny regelversion `15f69c69b119`.

## 0.26.0 – 2026-12-16
Styring og kontrol af kodeændringer ([specs/026](specs/026-aendringskontrol/spec.md)).

- **Tilføjet:** Browser-røgtest af alle skærme i CI (`scripts/smoke_ui.cjs`), `pip-audit`, CodeQL og Dependabot.
- **Tilføjet:** Versionsnumre, denne ændringslog og automatiske release notes ved tag (`.github/workflows/release.yml`).
- **Tilføjet:** Teknisk dokumentation, kapitel 12 »Styring af kodeændringer« – redegørelse til kolleger.
- **Rettet:** Ved hurtige skift mellem AI-systemer kunne webfladen vise »Noget gik galt« eller den forkerte skærm.
- **Ændret:** CI kører med `contents: read`. Kapitel 02, 05, 06, 07, 09, 10 og 11 er ajourført.
- Regler og vurderinger er uændrede (regelversion `2bd061a49784`, golden master 0 af 3.012).

## 0.25.0 – 2026-12-15
Første version med tag. Samler specs 001–025; forløbet er beskrevet i
[kap. 04](docs/teknisk/04-udviklingsforloeb.md). Seneste specs:

- [specs/025](specs/025-dokumentskabeloner/spec.md) – skabeloner for alle krav, der opfyldes i AI Governance.
- [specs/024](specs/024-kravimplementering/spec.md) – vejledning i kravimplementering, evidens ved Implementeret,
  begrundelse ved Ikke relevant, opgaver pr. system og CSV-eksport.
- [specs/023](specs/023-slettefrister/spec.md) – forudfyldte slettefrister i art. 30-inputtet.
- [specs/022](specs/022-forstaaelige-spoergsmaal/spec.md) – spørgsmål i hverdagssprog.
