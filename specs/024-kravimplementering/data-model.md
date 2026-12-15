# Datamodel – 024 Kravimplementering

## Obligation (nye felter)
| Felt | Type | Betydning |
|---|---|---|
| `evidence_ref` | `str \| None` | Hvor evidensen ligger: kontrol-id, sagsnummer, model-id eller dokument-id. Krævet ved `implemented`; bevares ved `in_progress`; fjernes ved `open` og `not_applicable` uden ny henvisning |
| `status_note` | `str \| None` | Begrundelse/bemærkning. Krævet ved `not_applicable` |

Begge føres videre af `obligations.derive` ved genberegning og sendes i Decision Focus' `requirement_assessments`.

## knowledge/mappings/implementation.yaml
- `systems.<målsystem>`: `title`, `description` (hvor), `summary` (hvem), `guidance` (trin), `label` (forventet
  henvisning).
- `requirements.<krav-id>`: valgfri `description`, `summary`, `guidance`, der erstatter systemets standard.

Ingen nye fakta i `classification.py`.
