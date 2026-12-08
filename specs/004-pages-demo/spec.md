# Feature Specification: Demo på GitHub Pages

**Feature Branch**: `004-pages-demo` | **Created**: 2026-12-08 | **Status**: Implemented
**Input**: "Kan den køre på GitHub Pages? … Ja, byg demoen til GitHub Pages"

## Kontekst
GitHub Pages serverer kun statiske filer. Løsningen har en Python-server (FastAPI + SQLite). Demoen kører
**den samme Python-kode** (klassifikation, vidensbase, service, views, revisionsspor) i browseren via Pyodide.

## User Stories
### US1 – Prøv løsningen uden installation (P1)
Som interessent (fx på iPad) vil jeg åbne et link og registrere og vurdere AI-systemer.
1. **Given** demo-linket, **Then** vises inventaret med pensionsreferencescenarierne efter få sekunders indlæsning.
2. **When** jeg registrerer et system, **Then** klassificeres det med præcis samme regler som serverversionen.
3. **When** jeg genindlæser siden, **Then** er mine data bevaret (kun i min browser).
4. **When** jeg vælger "Nulstil demo", **Then** gendannes referencescenarierne.

### US2 – Ærlig om begrænsninger (P1)
1. **Then** viser et banner, at det er en demo, og at data kun gemmes lokalt.
2. **When** jeg synkroniserer til ServiceNow/Decision Focus/ARIS, **Then** vises payload, og der registreres en *simuleret* synkronisering – intet sendes.
3. **When** jeg åbner assistenten eller opslag i ServiceNow, **Then** forklares det, at funktionen kræver serverinstallation.

## Requirements
- **FR-401**: API-logik samles i `web/api.py` (`GovernanceApi` + `dispatch`) og bruges af både FastAPI og demoen – ingen dobbelt forretningslogik.
- **FR-402**: Demo-transport i frontend (`window.AIGOV_TRANSPORT`); uden den bruges `fetch` som hidtil.
- **FR-403**: Persistens i IndexedDB (IDBFS) efter hver ændring.
- **FR-404**: Pyodide og nødvendige pakker hostes i selve Pages-sitet (ingen runtime-CDN – constitution).
- **FR-405**: GitHub Actions-workflow bygger og udruller ved push til `main`.
- **FR-406**: Dossier-download virker i begge tilstande (Blob i stedet for direkte link).

## Success Criteria
- **SC-401**: `dispatch` er testet med CPython for alle ruter, der bruges af frontend.
- **SC-402**: Demoen er verificeret i headless Chromium: indlæsning, registrering, persistens efter reload.

## Afgrænsning
Ingen rigtige integrationer, ingen Claude-assistent, ingen fælles data. Demoen er offentlig – brug ikke fortrolige oplysninger.
