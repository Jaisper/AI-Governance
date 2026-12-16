# 026 – Styring og kontrol af kodeændringer

**Status:** Implementeret · **Dato:** 16.12.2026

## Baggrund
Kolleger spørger, om der er styr på kodeændringerne, når en AI skriver koden. Processen er beskrevet i kapitel
05–07 og 11, men spredt og delvist forældet. To anbefalede kontroller manglede: automatiske browsertests og
sikkerhedsscanning.

## Krav
- **FR-1** En kort, ikke-teknisk redegørelse (`docs/teknisk/12-styring-af-kodeaendringer.md`): forløbet for en
  ændring, værnene og hvad de fanger, konkrete eksempler, hvad AI'en ikke må, og hvad der mangler før produktion.
- **FR-2** Forældede oplysninger i kapitel 02, 05, 06, 07 og 10 rettes.
- **FR-3** Browser-røgtest (`scripts/smoke_ui.cjs`, Playwright/Chromium) af alle skærme for referencescenarierne,
  hurtige skift mellem systemer og statusdialogen. Kører i CI (job `ui-smoke`).
- **FR-4** Sikkerhedsscanning: `pip-audit` i CI (job `dependency-audit`), CodeQL for Python og JavaScript, og
  Dependabot for pip og GitHub Actions. CI-workflowet får `contents: read` som rettighed.
- **FR-5** Fejlen, røgtesten fandt, rettes: Skiftede man hurtigt mellem to AI-systemer, kunne en tidligere skærm,
  der stadig hentede data, vise »Noget gik galt« eller skrive over den nyeste. Routeren giver hver navigation et
  løbenummer; en forældet navigation hverken viser fejl eller overtager tilstanden, og bliver den færdig sidst, vises
  den nyeste igen.
- **FR-6** Versionsnumre: koden følger semantisk versionering. Versionen står i `pyproject.toml` og
  `ai_governance.__version__` og tagges `vX.Y.Z`. 0.25.0 er første version med tag (specs 001–025), 0.26.0 er denne.
- **FR-7** Ændringslog: `CHANGELOG.md` i roden har en sektion pr. release med en sammenfatning på hverdagsdansk.
  Den øverste sektion svarer til versionen i koden (testes).
- **FR-8** Release notes: `scripts/release_notes.py` laver noter ud fra forskellen mellem to versioner. De viser specs,
  regelversion før og efter, ændrede vurderinger i golden master og berørte filer pr. gennemgangspakke P1–P10. Alle
  kildefiler skal høre til en pakke (testes). `release.yml` opretter en GitHub-release, når et tag pushes.

## Afgrænsning
Branch protection, CODEOWNERS, secret scanning og menneskelig kodegennemgang kræver beslutninger og
administratoradgang. De er beskrevet som anbefalinger i kapitel 12 §5 og kapitel 07 §3.
