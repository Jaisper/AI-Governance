# Datamodel – 025 Dokumentskabeloner

Ingen nye felter i modellerne og ingen nye fakta i `classification.py`. Nye dokumenttyper (YAML, se
`knowledge/artefacts/README.md`):

| id | id_prefix | Udløses af | `outcome` |
|---|---|---|---|
| `scope` | SCOPE | `req.AIA-SCOPE-REVIEW` | `ai_system`, `not_ai_system` (begge opfylder kravet) |
| `legal_basis` | GRUND | et af de seks krav | – |
| `deployer_input` | INPUT | `req.AIA-ART26-4-D` eller `req.AIA-ART26-9-D` | – |
| `employee_info` | MED | `req.AIA-ART26-7-D` eller `req.PEN-HR` | – |
| `annex_iv` | TD | et af `req.AIA-ART10/11/13/14-P` | – |
| `conformity` | CE | `req.AIA-ART43-49` | – |
| `gpai` | GPAI | `req.AIA-GPAI-PROVIDER` | – |
| `misuse_safeguards` | MIS | `req.AIA-ART5-SYNTH-P` | `sufficient` (opfylder), `insufficient` (opfylder ikke; åbent punkt) |

Ny `platform_coverage`-nøgle i fasttrack-profilen `copilot_studio`: `legal_basis` (GDPR-ART5-6).
