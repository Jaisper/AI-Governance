# Dokumenttyper (specs/007-dokumenter)

Én YAML-fil pr. dokumenttype. Felter:

- `id`, `title`, `short`, `reference`, `id_prefix`, `order`, `description`
- `trigger` – betingelse (samme syntaks som `applies_when`). Konteksten indeholder alle fakta,
  `answers.<id>`, `req.<krav-id>` (true når kravet gælder), `dpia.exists/status`, `doc.<type>.exists/status`.
- `trigger_text` – kort forklaring til brugeren af, hvorfor dokumentet kræves
- `satisfies` – krav, der sættes til *implementeret*, når (alle udløste dokumenter for kravet er) godkendt
- `format` – `document` (Markdown) eller `register` (én linje; CSV/kopiér til Excel)
- `workflow.review` – rolle der gennemgår (udelades: udkast → godkendt); `workflow.approved_label`
- `review_months` – valgfrit fast interval for revurdering (ellers governance-niveauets interval, specs/016)
- `outcome` – valgfri struktureret konklusion (`label`, `options` med `label`, `satisfies` og ved afvisning `issue` og
  `reference`). Konklusionen skal vælges før godkendelse; kun udfald med `satisfies: true` opfylder kravet (specs/016)
- `sections` – `id`, `title`, `reference`, `kind` (`text`/`line`), `required` (`review`/`approve`/false),
  `when`, `guidance`, `value` (skabelon eller liste af `{when, text}`; første match bruges – med `value_mode: all` alle matchende, adskilt af
  semikolon) og `prefill`
  (spørgsmål, der indsættes som "spørgsmål → svar", hvis `value` er tom)

Pladsholdere: `{a:<spørgsmål>}`, `{f:<fakta>}`, `{sys:id}`, `{sys:name}`, `{org}`, `{today}`, `{dpia:id}`,
`{dpia:status}`, `{dpia:<afsnit>}`, `{dpia:risks}`, `{doc:<type>:id}`, `{doc:<type>:status}`.
`[[ ... ]]` udelades, hvis en pladsholder i segmentet er tom. Tekst som `[angiv frist]` markerer et felt, brugeren
skal udfylde: dokumentet kan ikke sendes til gennemgang eller godkendes, før alle `[angiv …]` er erstattet (specs/023).
