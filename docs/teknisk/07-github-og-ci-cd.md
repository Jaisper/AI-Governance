# 07 – GitHub og CI/CD

## 1. Repository
| | |
|---|---|
| Repo | `Jaisper/AI-Governance` (**offentligt**) |
| Standardgren | `main`, lineær historik (kun fast-forward) |
| Arbejdsgrene | `claude/<emne>-<spec>`. Gamle grene kan slettes efter merge |
| Demo | https://jaisper.github.io/AI-Governance/ (GitHub Pages, `noindex`) |
| Licens | Ingen `LICENSE`-fil (se kap. 05 §5.3) |

### Mappestruktur
```
.github/workflows/   ci.yml, codeql.yml, pages.yml
.github/             pull_request_template.md (tjekliste), CODEOWNERS.example (forslag), dependabot.yml
.specify/memory/     constitution.md
CLAUDE.md            arbejdsinstruks for Claude Code
config/              settings.example.yaml (settings.yaml er gitignored)
docs/                arkitektur, integrationer, vedligehold, traceability (genereret),
                     guide/ (brugervejledning), teknisk/ (denne dokumentation),
                     praesentationer/, skaermbilleder/
examples/            referencescenarier (bruges af tests og demo)
knowledge/           vidensbasen (YAML) + CHANGELOG.md
scripts/             build_pages.py, build_traceability.py
specs/               001–017
src/ai_governance/   koden
tests/               pytest
```

## 2. Workflows

### `ci.yml` – test
- **Udløses** ved hvert push og hver pull request på alle grene.
- **Kører** på `ubuntu-latest` med Python 3.12: `pip install -e ".[dev]"`, derefter `ruff check .`,
  `pytest -q --cov=src/ai_governance` (fejler under 80 % grendækning; omfatter golden master for klassifikationen) og et
  syntakstjek af webfladens ES-moduler med `node --check` (specs/019).
- **Job `ui-smoke`** (specs/026): importerer referencescenarierne, starter serveren og kører
  `scripts/smoke_ui.cjs` i Chromium (Playwright). Fejler ved JavaScript-fejl, serverfejl eller fejlsider.
- **Job `dependency-audit`** (specs/026): `pip-audit` over de installerede afhængigheder.
- **Rettigheder:** `contents: read`. Der bruges ingen hemmeligheder.

### `codeql.yml` – statisk sikkerhedsanalyse
- **Udløses** ved push til `main`, ved pull requests og hver mandag.
- **Analyserer** Python og JavaScript med CodeQL. Fund vises under Security → Code scanning.
- **Rettigheder:** `contents: read`, `security-events: write`.

### `dependabot.yml`
Ugentlige pull requests med opdateringer af Python-afhængigheder og GitHub Actions.

### `release.yml` – release (specs/026, 029)
- **Udløses** ved push til `main` og manuelt (`workflow_dispatch`).
- **Finder** versionerne i `CHANGELOG.md` uden tag med `scripts/release_tags.py`. Hver version tagges på den commit,
  der første gang satte versionen i `pyproject.toml`. Har alle versioner tag, stopper jobbet her.
- **Kører** testene og opretter derefter tag `vX.Y.Z` og GitHub-release for hver manglende version, ældste først.
  Ingen skal tagge manuelt. Release notes laves af `scripts/release_notes.py` ud fra forskellen til forrige
  version: specs, regelversion, golden master og berørte filer pr. gennemgangspakke P1–P10 (kap. 09 §3).
- **Rettigheder:** `contents: write` – kun til at oprette releasen.

### `pages.yml` – demo
- **Udløses** ved push til `main` og manuelt (`workflow_dispatch`).
- **Build-job:**
  1. Installerer pakken og kører `pytest -q` igen, så en rød test stopper udrulningen.
  2. Kører `python scripts/build_pages.py --out _site`. Den henter Pyodide 0.27.7 fra jsDelivr og verificerer
     pakkernes SHA-256 mod `pyodide-lock.json`.
  3. Uploader artefaktet.
- **Deploy-job:** `actions/deploy-pages@v4` til miljøet `github-pages`.
- **Rettigheder:** `contents: read`, `pages: write`, `id-token: write` (OIDC til Pages).
- **Concurrency:** gruppen `pages` med `cancel-in-progress`.
- **Engangsopsætning:** Settings → Pages → Source: "GitHub Actions".

Der er ingen hemmeligheder i GitHub-miljøet. Demoen har ingen backend og intet Claude-kald.

## 3. Anbefalet opsætning før produktion
| Område | Anbefaling | Hvorfor |
|---|---|---|
| Synlighed | Overvej privat repo eller en intern fork som produktionskilde | Vidensbasens fortolkninger og arkitekturen er interne |
| Branch protection på `main` | Kræv PR, grøn CI og mindst én menneskelig godkendelse. Forbyd force-push | I dag håndhæves godkendelsen kun af processen (kap. 05) |
| CODEOWNERS | Forslag i `.github/CODEOWNERS.example` (pakkerne i [kap. 11](11-kodegennemgang.md)): `knowledge/` og klassifikationen → Compliance; lagring, HTTP-lag, Claude, integration og `.github/` → IT-sikkerhed | Constitution IV: ændringer i vidensbasen kræver Compliance-review |
| Actions | Pin på commit-SHA. Begræns `GITHUB_TOKEN` til `contents: read` som standard | Forsyningskæde |
| ~~Dependabot~~ | **Indført i specs/026** | – |
| Code scanning | **CodeQL indført i specs/026.** Slå secret scanning med push protection til under indstillingerne | Forebyggelse af lækkede nøgler |
| ~~CI-udvidelser~~ | **Indført:** `ruff` og `pytest-cov` (specs/019), `pip-audit` og browser-røgtest (specs/026) | – |
| ~~Releases~~ | **Indført i specs/026:** tags `vX.Y.Z`, `CHANGELOG.md` og automatiske release notes med regelversion og gennemgangspakker | – |
| Produktionsbuild | Separat workflow, der bygger en wheel eller et container-image med låste afhængigheder og signerer det | Pages-workflowet er kun til demoen |

## 4. Fra commit til demo
```mermaid
sequenceDiagram
  participant Dev as Claude Code / udvikler
  participant GH as GitHub
  participant CI as Actions: CI
  participant PG as Actions: Pages
  Dev->>GH: push claude/<gren>
  GH->>CI: pytest (gren)
  Dev->>GH: fast-forward main (efter godkendelse)
  GH->>CI: pytest (main)
  GH->>PG: pytest + build_pages + deploy
  PG-->>GH: demo opdateret
```

Status kan følges med `gh run list -R Jaisper/AI-Governance` eller under fanen Actions.
