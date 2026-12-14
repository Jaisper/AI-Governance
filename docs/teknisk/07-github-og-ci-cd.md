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
.github/workflows/   ci.yml, pages.yml
.github/             pull_request_template.md (tjekliste), CODEOWNERS.example (forslag)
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
- **Rettigheder:** standard (læsning). Der bruges ingen hemmeligheder.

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
| Dependabot | `pip` + `github-actions`, ugentligt | Sårbarheder i afhængigheder |
| Code scanning | CodeQL (Python + JavaScript) og secret scanning med push protection | Statisk analyse og forebyggelse af lækkede nøgler |
| CI-udvidelser | `pip-audit`, Playwright-røgtest af demoen (`ruff` og `pytest-cov` er indført i specs/019) | Se kap. 06 §5 |
| Releases | Tag versioner (`vX.Y.Z`) og angiv regelversionen i release-noten | Sporbarhed mellem kode, vidensbase og drift |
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
