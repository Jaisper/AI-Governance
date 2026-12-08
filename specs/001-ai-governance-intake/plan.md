# Implementation Plan: AI Governance – intake, klassifikation og integration

**Branch**: `001-ai-governance-intake` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

## Summary
Python-pakke `ai_governance` med en YAML-vidensbase (regulering, spørgeskema, datamapping), en
deterministisk klassifikations-/kravmotor, et SQLite governance-store med hash-kædet revisionsspor,
connectors til ServiceNow/Decision Focus/ARIS og to intake-flader: regelbaseret CLI og Claude-agent.

## Technical Context
**Language/Version**: Python 3.10+
**Primary Dependencies**: pydantic 2, PyYAML, requests; `anthropic` (valgfri, agent)
**Storage**: SQLite (`data/ai_governance.db`), udskifteligt
**Testing**: pytest
**Target Platform**: Linux/Windows server eller arbejdsstation; kan køres i CI
**Project Type**: single project (bibliotek + CLI)
**LLM**: Claude Opus 5.5 (`claude-opus-5-5`) via Messages API, manuel tool-loop (af hensyn til revisionsspor og menneskelig bekræftelse), adaptive thinking, server-side refusal fallback
**Constraints**: ingen hemmeligheder i repo; dry-run som standard; dansk brugertekst

## Constitution Check
| Princip | Opfyldelse |
|---|---|
| I Deterministisk | `classification.py` er ren funktion; agenten kalder den som værktøj |
| II Sporbarhed | `Rationale` med reference; krav i YAML med reference/kontrol/evidens |
| III Konservativ | "ved ikke" → strengeste udfald + åbent punkt |
| IV Regulering som data | `knowledge/*.yaml`, indlæst og valideret af `knowledge.py` |
| V Dataminimering | `mapping.py` læser kun fra `data_ownership.yaml`; test SC-003 |
| VI Revisionsspor | `store.py` hash-kæde, `verify_audit_chain` |
| VII Sikker integration | `sync` kræver `--apply`; credentials via env |
| VIII Tests | `tests/` med referencescenarier |

## Project Structure
```text
knowledge/
  regulations/   eu_ai_act.yaml, dora.yaml, gdpr.yaml, financial_sector.yaml, timeline.yaml
  intake/        questionnaire.yaml
  mappings/      data_ownership.yaml
src/ai_governance/
  models.py  conditions.py  knowledge.py  classification.py  obligations.py
  store.py   service.py     mapping.py    report.py         cli.py
  intake/    engine.py  cli_intake.py  agent.py  tools.py
  connectors/ base.py  servicenow.py  decision_focus.py  aris.py  registry.py
config/settings.example.yaml
examples/   kreditscoring.yaml  kundeservice-chatbot.yaml
tests/
docs/       arkitektur.md  integrationer.md  vedligehold.md
```

## Phases
- **Phase 0 – Research**: se [research.md](research.md)
- **Phase 1 – Design**: [data-model.md](data-model.md), [contracts/](contracts/)
- **Phase 2 – Tasks**: [tasks.md](tasks.md)
