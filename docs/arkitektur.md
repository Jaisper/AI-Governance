# Arkitektur

Kort overblik. Den fulde tekniske dokumentation står i [`docs/teknisk/`](teknisk/README.md).

```mermaid
flowchart LR
  U[Systemejer] -->|samtale| A[Claude-agent]
  U -->|guidet skema| I[CLI-intake]
  A -->|værktøjer| S[GovernanceService]
  I --> S
  A -.opslag/prefill.-> SN[(ServiceNow)]
  A -.opslag/prefill.-> AR[(ARIS)]
  S --> C[Klassifikation<br/>deterministisk]
  C --> O[Kravafledning<br/>knowledge/*.yaml]
  S --> ST[(Governance-store<br/>+ hash-kædet audit)]
  ST --> M[Mapping<br/>data_ownership.yaml]
  M -->|CMDB-CI, relationer| SN
  M -->|aktiv + kravvurderinger| DF[(Decision Focus)]
  M -->|objekt, proceslinks, kontrolpunkter| AR
  ST --> R[Dossier / rapport]
```

## Ansvarsdeling
- **Agenten** indsamler og forklarer. Den kan ikke ændre klassifikation, bekræfte svar uden brugerens accept
  eller synkronisere. Hvert værktøjskald logges.
- **Klassifikationen** er ren Python, reproducerbar og testet mod referencescenarier.
- **Vidensbasen** (YAML) ejes af Compliance.
- **Sync** er dry-run som standard; uændrede payloads skrives ikke igen.

## Governance-niveauer
| Niveau | Udløses af | Revurdering |
|---|---|---|
| 1 | Forbudt, højrisiko eller DORA-kritisk/ukendt | 12 mdr. |
| 2 | Begrænset risiko, DPIA, beslutningsmodel, ekstern leverandør + personoplysninger | 24 mdr. |
| 3 | Øvrige | 36 mdr. |

## Claude-agent
Messages API, `claude-opus-5-5`, adaptive thinking, `effort: medium`, manuel tool-loop (af hensyn til audit),
server-side refusal fallback. Værktøjerne kører i virksomhedens netværk, så interne systemer kan nås.
Alternativ: Claude Managed Agents (Anthropic hoster loop + sandbox) – kræver at værktøjer til interne systemer
eksponeres som custom tools/MCP.
