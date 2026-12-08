# Dokumenttyper (specs/007-dokumenter)

Én YAML-fil pr. dokumenttype. Felter:

- `id`, `title`, `short`, `reference`, `id_prefix`, `order`, `description`
- `trigger` – betingelse (samme syntaks som `applies_when`). Konteksten indeholder alle fakta,
  `answers.<id>`, `req.<krav-id>` (true når kravet gælder), `dpia.exists/status`, `doc.<type>.exists/status`.
- `trigger_text` – kort forklaring til brugeren af, hvorfor dokumentet kræves
- `satisfies` – krav, der sættes til *implementeret*, når (alle udløste dokumenter for kravet er) godkendt
- `format` – `document` (Markdown) eller `register` (én linje; CSV/kopiér til Excel)
- `workflow.review` – rolle der gennemgår (udelades: udkast → godkendt); `workflow.approved_label`
- `sections` – `id`, `title`, `reference`, `kind` (`text`/`line`), `required` (`review`/`approve`/false),
  `when`, `guidance`, `value` (skabelon eller liste af `{when, text}`; første match bruges) og `prefill`
  (spørgsmål, der indsættes som "spørgsmål → svar", hvis `value` er tom)

Pladsholdere: `{a:<spørgsmål>}`, `{f:<fakta>}`, `{sys:id}`, `{sys:name}`, `{org}`, `{today}`, `{dpia:id}`,
`{dpia:status}`, `{dpia:<afsnit>}`, `{dpia:risks}`, `{doc:<type>:id}`, `{doc:<type>:status}`.
`[[ ... ]]` udelades, hvis en pladsholder i segmentet er tom.
