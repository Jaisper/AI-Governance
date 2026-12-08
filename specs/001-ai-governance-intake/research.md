# Research: beslutninger

## R1 – Regelbaseret klassifikation frem for LLM-klassifikation
**Decision**: Klassifikation i Python-regler, LLM kun til samtale og forklaring.
**Rationale**: Tilsyn og revision kræver reproducerbarhed og begrundelse pr. konklusion.
**Alternatives**: LLM-klassifikation med structured output – afvist (ikke deterministisk, svær at revidere).

## R2 – Governance-store som system of record
**Decision**: Eget store holder hele dossieret; målsystemer får kun mappede felter.
**Rationale**: Ingen af de tre systemer er designet til AI Act-dossieret (bilag IV, FRIA, begrundelser); dataminimering.
**Alternatives**: Alt i GRC – afvist pga. manglende datamodel og intake-flow.

## R3 – Integrationsmønstre
| System | Mønster | Status |
|---|---|---|
| ServiceNow | Table API (`/api/now/table/{table}`), basic/OAuth | Kendt, standard REST |
| Decision Focus | Fil-eksport (JSON/CSV) + generisk REST-adapter | API-spec skal indhentes hos leverandør |
| ARIS | Fil-eksport (JSON/CSV til import-script) + konfigurerbar REST | Endpoints og metamodel verificeres mod jeres ARIS-version |

## R4 – Agentarkitektur
**Decision**: Messages API med manuel tool-loop, `claude-opus-5-5`, adaptive thinking, `effort: medium`, server-side refusal fallback (`fallbacks: "default"`).
**Rationale**: Manuel loop giver fuld logning af hvert værktøjskald til revisionssporet og mulighed for menneskelig bekræftelse. Tools kører i virksomhedens eget netværk (ServiceNow/ARIS er interne).
**Alternatives**: Claude Managed Agents (Anthropic hoster loop og sandbox) – mulig senere, men værktøjerne skal alligevel nå interne systemer; tool runner – mindre kontrol over audit.

## R5 – Anvendelsesdatoer
Kommissionens Digital Omnibus-forslag (nov. 2025) foreslår udskydelse af højrisikoforpligtelserne. Datoer holdes i `timeline.yaml` med `verify: true`.

## R6 – Afgrænsning af AI-system
Klassisk statistik (fx logistisk regression til kreditscore) er grænsetilfælde efter Kommissionens retningslinjer. Konservativt: behandles som AI-system + åbent punkt (krav AIA-SCOPE-REVIEW).
