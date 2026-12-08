# Datamodel: Dokumentmotor

## Artefact (i `AISystem.artefacts[type]`)
| Felt | Type | Note |
|---|---|---|
| id | str | `<PREFIX>-<nr>`, fx `FRIA-0001` |
| type | str | nøgle i `knowledge/artefacts/<type>.yaml` |
| status | `draft` \| `review` \| `approved` | `review` kun hvis forløbet har gennemgang |
| sections | dict[str,str] | afsnits-/kolonneindhold |
| reviewer, review_note | str | gennemgang (fx Compliance, DPO) |
| trigger_at_creation | list[str] | de krav der udløste dokumentet |
| created_at, approved_by, approved_at, review_due | str | |

## Kontekst for betingelser (`when`)
Alle klassifikationsfakta, `answers.<id>`, `req.<krav-id>` (true når kravet gælder), `dpia.exists`,
`dpia.status`, `doc.<type>.exists`, `doc.<type>.status`.

## Skabelonpladsholdere
`{a:<spørgsmål>}` (visningsværdi), `{f:<fakta>}`, `{sys:id}`, `{sys:name}`, `{org}`, `{today}`,
`{dpia:id}`, `{dpia:status}`, `{dpia:<afsnit>}`, `{dpia:risks}`, `{doc:<type>:id}`, `{doc:<type>:status}`.
`[[ ... ]]` udelades, hvis en pladsholder i segmentet er tom.
