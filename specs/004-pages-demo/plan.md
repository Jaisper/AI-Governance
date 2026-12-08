# Implementation Plan: Demo på GitHub Pages

## Approach
1. Refaktorér `web/app.py`: endpoint-logik → `web/api.py` (`GovernanceApi`, `ApiError`, `dispatch`). FastAPI-ruterne bliver tynde.
2. `web/demo.py`: `DemoConnector` (simuleret sync, tomme opslag), agent-fabrik der melder utilgængelig, `seed()`, `Demo.handle()` til JS.
3. `connectors/base.py`: `requests` importeres dovent (findes ikke nødvendigvis i Pyodide).
4. Frontend: `api()` bruger `window.AIGOV_TRANSPORT` hvis sat; dossier hentes via `api()` og downloades som Blob; relative stier i `index.html`.
5. `web/static/demo.js`: indlæser Pyodide, pakker og app-zip, monterer IDBFS, sætter transport, viser banner + nulstil.
6. `scripts/build_pages.py`: bygger `_site/` (statiske filer, app-zip, Pyodide-kerne og wheels opløst fra `pyodide-lock.json`) fra lokal mappe eller URL.
7. `.github/workflows/pages.yml`: test → build → deploy.

## Constitution Check
| Princip | Opfyldelse |
|---|---|
| I Deterministisk | Samme Python-kode i browser og server |
| VI Revisionsspor | Hash-kæden føres også i demoen; simuleret sync logges som `sync.<target>` med "demo"-id |
| VII Sikker integration | Demo kan ikke sende data – DemoConnector |
| VIII Tests | `dispatch` testet; Playwright-verifikation af bygget site |
| Rammer (ingen CDN) | Pyodide hostes i sitet |
