# Contract: JSON-API (`/api`)

| Metode | Sti | Beskrivelse |
|---|---|---|
| GET | `/api/meta` | Spørgeskema (trin, spørgsmål med `informs`/`sync_to`), områder, målsystemer, frister |
| GET | `/api/systems` | Porteføljeoversigt + nøgletal |
| POST | `/api/systems` | Opret system → tilstand |
| GET | `/api/systems/{id}` | Fuld tilstand (se nedenfor) |
| PATCH | `/api/systems/{id}/answers` | `{answers: {qid: value|null}}` → tilstand + `errors` (null = ryd) |
| POST | `/api/systems/{id}/confirm` | `{question_ids: [...]}` → tilstand |
| PATCH | `/api/systems/{id}/obligations/{req}` | `{status, note?}` → tilstand |
| GET | `/api/systems/{id}/integration` | Payload, felter og status pr. mål + hvad der bliver i store |
| POST | `/api/systems/{id}/sync/{target}` | Synkronisér (kræver `{confirm: true}`) |
| GET | `/api/systems/{id}/audit` | Systemets revisionsspor |
| GET | `/api/systems/{id}/report.md` | Dossier (Markdown, download) |
| GET | `/api/lookup/{system}?q=` | Søg i ServiceNow/ARIS/Decision Focus |
| POST | `/api/systems/{id}/prefill` | `{system, ref}` → tilstand |
| POST | `/api/systems/{id}/chat` | `{message}` → `{replies, state}`; 503 hvis agent ikke konfigureret |
| GET | `/api/requirements` | Kravbibliotek med antal systemer pr. krav |
| GET | `/api/audit/verify` | `{ok, message}` |

## Tilstand (`state`)
```json
{
  "system": {"id", "name", "version", "answers": {qid: {value, source, confirmed}}},
  "applicable": ["qid", ...],
  "sections": [{"id", "answered", "required", "complete"}],
  "completeness": 0.0-1.0,
  "missing_required": ["qid"],
  "classification": {"facts", "rationale", "governance_tier", "review_interval_months", "open_points"},
  "obligations": [...],
  "sync": {"servicenow": "never|current|changed", ...},
  "next_step": "registrering|vurdering"
}
```
