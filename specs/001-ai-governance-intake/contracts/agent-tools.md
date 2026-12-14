# Contract: Agent-værktøjer (Claude tool use)

Alle værktøjer har `strict: true` og `additionalProperties: false`. Hvert kald logges i revisionssporet.

| Værktøj | Input | Output |
|---|---|---|
| `get_open_questions` | `{limit?}` | Relevante ubesvarede/ubekræftede spørgsmål med type, valgmuligheder, hjælp og prefill-kilde |
| `record_answers` | `{answers: [{question_id, value, user_stated: bool}]}` | Fejl + opdateret klassifikationsresumé. `user_stated=false` ⇒ `agent_inferred`, ubekræftet |
| `lookup_external` | `{system: servicenow|aris|decision_focus, query}` | Kandidater (navn, ref, nøglefelter) |
| `prefill_from_external` | `{system, ref}` | Registrerede ubekræftede svar |
| `get_classification` | `{}` | Fakta, begrundelser, governance-niveau, åbne punkter, gældende krav |

Agenten må ikke ændre klassifikation direkte, ikke synkronisere til målsystemer og ikke bekræfte svar uden brugerens accept.

> **specs/018 FR-2:** `confirm_answers` er fjernet. Kun mennesker bekræfter svar – med **Bekræft** i formularen eller
> det faste ja/nej-spørgsmål i `aigov agent`. Svar, brugeren selv giver i samtalen, gemmes med kilden `agent`.
