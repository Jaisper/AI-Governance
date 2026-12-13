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
tilsynspraksis må aldrig fremstå som lov (specs/011 FR-12). Ændres et kravs tekst, markeres systemer med status
sat mod den gamle tekst "skal genbekræftes".

**Regelversion og CHANGELOG (specs/013):** Regelversionen er et hash af vidensbasens normative indhold
(betingelser, ids, kildetyper, referencer, datoer, kontroller og evidens). Hjælpetekster, titler, beskrivelser,
skabeloner og formatering ændrer den ikke (`EDITORIAL_KEYS` i `knowledge.py`). Ændres versionen, skal en linje
tilføjes øverst i [`knowledge/CHANGELOG.md`](../knowledge/CHANGELOG.md) – det testes. Find den nye version med
`python -c "from ai_governance import knowledge; print(knowledge.rule_version())"`, og kør `aigov reassess` efter
udrulning.

Kør `python scripts/build_traceability.py` bagefter – `docs/traceability.md` skal være ajour (testes).

`tests/test_knowledge.py` fejler, hvis et krav refererer til ukendte fakta, eller et spørgsmål har en
betingelse på et senere spørgsmål.

## Nyt spørgsmål
Tilføj i `knowledge/intake/questionnaire.yaml`. Bruges det i klassifikationen, så opdatér
`classification.py`, `data-model.md` og tilføj test. Skal det til et målsystem, så tilføj det i
`data_ownership.yaml`.

## Genklassifikation efter ændringer
```bash
aigov reassess   # genberegner alle forældede systemer (specs/012)
```
En vurdering er forældet, når en genberegning med dagens dato og den aktuelle regelversion giver et andet
resultat (ændret vidensbase eller en indtrådt anvendelsesdato). Genberegningen logges som
`classification.reassessed`. Serveren kører den automatisk ved opstart; slå det fra med
`AIGOV_REASSESS_ON_START=0`. API: `POST /api/reassess` med `{"system_ids": [...]}` (valgfrit).
Kravstatus bevares; nye krav oprettes som `open`. Godkendte DPIA'er og dokumenter, hvis grundlag er ændret,
markeres *Skal genbekræftes* (`approval.needs_review`).

## Beslutninger, der kræver mennesker
Art. 6(3)-undtagelsen og den dataansvarliges DPIA-beslutning (art. 35(1)) træffes i appen af Legal/Compliance og
den dataansvarlige – aldrig via svar. Beslutningen bindes til sit grundlag og bortfalder, hvis svarene ændres.
DPO'en rådgiver, men godkender ikke DPIA'en, og DPO'ens navn skal angives ved DPIA-beslutningen.
Overgangsreglen i art. 111(2) påberåbes ud fra svarene, men skal bekræftes eller afvises af Legal (beslutningen
`art111_2`); først en bekræftelse gør højrisikokravene til "kommende".

## Periodisk review
- Kvartalsvis: `timeline.yaml` (punkter med `verify: true`), nye retningslinjer fra Kommissionen, EBA, ESMA,
  EIOPA og Finanstilsynet.
- Krav med `verification: unverified` eller `pending_legal_review` (se `docs/traceability.md`) gennemgås af Legal.
