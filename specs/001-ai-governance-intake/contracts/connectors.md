# Contract: Connectors

```python
class Connector(Protocol):
    name: str
    def lookup(self, query: str) -> list[dict]          # kandidater til forudfyldning
    def prefill(self, ref: str) -> dict[str, Any]       # spørgsmåls-id -> værdi
    def upsert(self, payload: dict, external_id: str | None) -> str   # returnerer ekstern id
```

## ServiceNow (Table API)
- `GET /api/now/table/{table}?sysparm_query=nameLIKE{q}&sysparm_limit=10&sysparm_display_value=true`
- `POST /api/now/table/{table}` (opret) · `PATCH /api/now/table/{table}/{sys_id}` (opdatér)
- Relation: `POST /api/now/table/cmdb_rel_ci` med `parent`, `child`, `type`
- Auth: `SERVICENOW_USER`/`SERVICENOW_PASSWORD` eller `SERVICENOW_TOKEN` (Bearer)

## Decision Focus
- Standard: fil-eksport `asset.json`, `requirement_assessments.csv`
- Valgfri REST: `DECISION_FOCUS_BASE_URL` + endpoints i `config/settings.yaml` (skal aftales med leverandør)

## ARIS
- Standard: fil-eksport `aris_object.json`, `aris_process_links.csv` (til import-script/report)
- Valgfri REST: `ARIS_BASE_URL`, database og endpoints i `config/settings.yaml` (verificér mod ARIS-version)

Fejl i ét mål påvirker ikke store eller andre mål. Hver sync logges i revisionssporet.
