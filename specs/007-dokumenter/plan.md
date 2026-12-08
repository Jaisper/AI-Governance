# Plan: Dokumentmotor

## Constitution Check
- Regler i YAML, ikke Python: udløsere, afsnit og forudfyldning ligger i `knowledge/artefacts/`. ✓
- Sporbarhed: hver dokumenttype og hvert afsnit har `reference`; ændringer logges i revisionssporet. ✓
- Dataejerskab: kun status-felter sendes til Decision Focus via `data_ownership.yaml`; indhold bliver i store. ✓
- Dansk brugertekst, engelsk kode. ✓
- Konservativ: udløsere bygger på de eksisterende krav (som selv er konservative ved uafklarede svar). ✓

## Design
- `artefacts.py`: indlæsning, kontekst (fakta + `answers.*` + `req.<ID>` + `dpia.*` + `doc.<type>.*`),
  udløsning, forudfyldning (skabeloner med `{a:..}`, `{f:..}`, `{sys:..}`, `{org}`, `{dpia:..}`, valgfri
  segmenter `[[..]]`, betingede varianter), validering, forløb, Markdown/CSV/TSV.
- Model `Artefact` + `AISystem.artefacts: dict[type, Artefact]`.
- Service: `create_artefact`, `update_artefact`, `set_artefact_status` (låst via store-lock).
- API: `/api/systems/{id}/documents[/{type}[/status|/export.md|/export.csv]]`, `/api/documents/{type}/export.csv`.
- UI: kortet "Dokumenter" på Vurdering, generisk dokumentside, kopiér/download.
- CLI: `aigov doc ID TYPE [--create] [--out]`, `aigov export TYPE [--out]`.
