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
  source_type: binding_eu            # binding_eu | binding_dk | supervisory | supervisory_by_analogy | internal_policy | internal_interpretation
  verification: verified_primary     # verified_primary | unverified | pending_legal_review
  verified_on: "2026-12-12"          # påkrævet ved verified_primary
  applies_from: "2027-12-02"         # før datoen er kravet "fremtidigt"
  transitional: aia_111_2            # valgfri overgangsregel (knowledge/rules/classification.yaml)
  preparation: …                     # forberedende kontrol, mens kravet er fremtidigt
```

Fælles værdier kan stå under `defaults:` øverst i filen. Kildetypen skal være korrekt: intern politik og
tilsynspraksis må aldrig fremstå som lov (specs/011 FR-12). Ændres et krav, ændres regelversionen, og systemer
med status sat mod den gamle tekst markeres "skal genbekræftes".

Kør `python scripts/build_traceability.py` bagefter – `docs/traceability.md` skal være ajour (testes).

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

## Beslutninger, der kræver mennesker
Art. 6(3)-undtagelsen og den dataansvarliges DPIA-beslutning (art. 35(1)) træffes i appen af Legal/Compliance og
den dataansvarlige – aldrig via svar. Beslutningen bindes til sit grundlag og bortfalder, hvis svarene ændres.
DPO'en rådgiver, men godkender ikke DPIA'en.

## Periodisk review
- Kvartalsvis: `timeline.yaml` (punkter med `verify: true`), nye retningslinjer fra Kommissionen, EBA, ESMA,
  EIOPA og Finanstilsynet.
- Krav med `verification: unverified` eller `pending_legal_review` (se `docs/traceability.md`) gennemgås af Legal.
