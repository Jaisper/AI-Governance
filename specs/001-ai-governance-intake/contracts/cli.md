# Contract: CLI `aigov`

| Kommando | Beskrivelse |
|---|---|
| `aigov new` | Opret tomt AI-system, udskriv id |
| `aigov intake [ID] [--prefill]` | Regelbaseret guidet intake (uden LLM) |
| `aigov agent [ID]` | Claude-samtaleagent til intake |
| `aigov import FILE.yaml [--id ID]` | Importér svar fra YAML |
| `aigov list` | Inventaroversigt (id, navn, risikoklasse, niveau, åbne krav) |
| `aigov show ID` | Svar, klassifikation, krav |
| `aigov classify ID` | Genberegn klassifikation |
| `aigov status ID REQ STATUS [--note]` | Opdatér kravstatus |
| `aigov plan ID [--target T]` | Vis payload(s) uden at skrive |
| `aigov sync ID --target T [--apply]` | Synkronisér (dry-run uden `--apply`) |
| `aigov export ID --target T --out DIR` | Fil-eksport (JSON + CSV) |
| `aigov report ID [--out FILE]` | Markdown-dossier |
| `aigov audit [ID] [--verify]` | Vis/verificér revisionsspor |

Fælles: `--db PATH` (ellers `AIGOV_DB`), `--actor NAVN` (ellers `$USER`). Exit-kode ≠ 0 ved fejl.
