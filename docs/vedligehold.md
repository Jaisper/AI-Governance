# Vedligehold af vidensbasen

Vidensbasen ejes af Compliance. Ændringer sker via pull request med review fra Compliance og grøn CI.

## Nyt krav
Tilføj under `requirements:` i relevant fil i `knowledge/regulations/`:

```yaml
- id: AIA-ARTxx            # unikt på tværs af filer
  reference: Art. xx
  title: …
  summary: …
  applies_when: {fact: ai_act.risk_class, eq: high}   # kun fakta fra specs/…/data-model.md
  control: …
  evidence: [ … ]
  system_of_record: decision_focus   # servicenow | decision_focus | aris | governance_store
```

`tests/test_knowledge.py` fejler, hvis et krav refererer til ukendte fakta, eller et spørgsmål har en
betingelse på et senere spørgsmål.

## Nyt spørgsmål
Tilføj i `knowledge/intake/questionnaire.yaml`. Bruges det i klassifikationen, så opdatér
`classification.py`, `data-model.md` og tilføj test. Skal det til et målsystem, så tilføj det i
`data_ownership.yaml`.

## Genklassifikation efter ændringer
```bash
for id in $(aigov list | awk 'NR>1{print $1}'); do aigov classify $id > /dev/null; done
```
Kravstatus bevares; nye krav oprettes som `open`.

## Periodisk review
- Kvartalsvis: `timeline.yaml` (punkter med `verify: true`), nye retningslinjer fra Kommissionen, EBA, ESMA,
  EIOPA og Finanstilsynet.
