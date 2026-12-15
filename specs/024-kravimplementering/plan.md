# Plan – 024 Kravimplementering

| Krav | Hvor |
|---|---|
| FR-1 | `knowledge/mappings/implementation.yaml`; `implementation.for_obligation`, `_documents`; `views.state` (`implementation` pr. krav); `assessment.js` (`obHowTo`) |
| FR-2, FR-3 | `service._set_obligation_status` (ValueError → 400 i `api.obligation`); automatisk henvisning i DPIA-beslutning, DPIA- og dokumentgodkendelse; statusdialogen `setObligationStatus` i `assessment.js`; `aigov status --evidence` |
| FR-4 | `models.Obligation.evidence_ref`, `status_note`; `obligations.derive` fører dem videre; `mapping.build_payload` (Decision Focus) |
| FR-5 | `implementation.tasks`; `views.state["tasks"]`; `assessment.js` (`taskCards`) |
| FR-6 | `implementation.export_rows`, `EXPORT_HEADER`; `api.export_obligations` og ruten i `_ROUTES`; knap i kravlisten |
| FR-7 | `docs/guide/04-vurdering.md` |
| Tests | `tests/test_implementation.py` (7); eksisterende tests angiver nu henvisning ved Implementeret |

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Uændret; klassifikationen berøres ikke (golden master 0 af 3012) |
| II. Sporbarhed | Henvisning og begrundelse står i revisionssporet og i Decision Focus-payloadet |
| III. Konservativ | Ja; Implementeret og Ikke relevant kan ikke sættes uden grundlag |
| IV. Regulering som data | Ja; vejledningen ligger i `knowledge/mappings/implementation.yaml` |
| V. Dataminimering | Henvisninger er id'er, ikke indhold. `evidence_ref`/`status_note` sendes kun til Decision Focus |
| VI. Revisionsspor | `obligation.status` logger også `evidence_ref` |
| VII. Sikker integration | CSV-eksporten bruger samme værn mod formelinjektion som dokumenteksporten (`artefacts.to_csv`) |
| VIII. Testdisciplin | Nye tests for vejledning, krav til henvisning/begrundelse, bevarelse, opgaver og eksport |
