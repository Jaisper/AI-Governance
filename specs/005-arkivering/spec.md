# Feature Specification: Slet/arkivér AI-system

**Feature Branch**: `005-arkivering` | **Created**: 2026-12-08 | **Status**: Implemented
**Input**: "Hvordan sletter man en entry" → "Ja, byg Slet/arkivér-knappen"

## Kontekst
Revisionssporet er append-only (constitution VI). Et AI-system må derfor ikke slettes fysisk; det **arkiveres**:
det forsvinder fra det aktive inventar, men data og historik bevares og kan gendannes.

## User Stories
### US1 – Arkivér (P1)
1. **Given** et system, **When** jeg vælger "Slet/arkivér", **Then** skal jeg angive en begrundelse og bekræfte.
2. **Then** forsvinder systemet fra inventar, nøgletal og kravbibliotekets tællinger.
3. **Then** registreres `system.archived` med aktør, tidspunkt og begrundelse i revisionssporet; tidligere hændelser bevares og hash-kæden er intakt.
4. **Given** systemet er synkroniseret til målsystemer, **Then** advares der om, at posterne dér skal lukkes manuelt (og referencerne gemmes på arkiveringen).
5. **Given** et arkiveret system, **Then** kan svar, kravstatus og synkronisering ikke ændres (HTTP 409), men dossier og revisionsspor kan læses.

### US2 – Gendan (P1)
1. **Given** "Vis arkiverede" i inventaret, **Then** ses arkiverede systemer med begrundelse.
2. **When** jeg gendanner, **Then** er systemet aktivt igen med uændrede data, og `system.restored` logges.

## Requirements
- **FR-501**: `AISystem.archived` (begrundelse, af, tidspunkt, eksterne referencer).
- **FR-502**: `GovernanceService.archive/restore`; ændringer på arkiverede systemer afvises (også i CLI og sync).
- **FR-503**: API `POST /api/systems/{id}/archive` (`reason`, `confirm: true`) og `POST /api/systems/{id}/restore`.
- **FR-504**: CLI `aigov archive ID --reason …` og `aigov restore ID`; `aigov list --archived`.
- **FR-505**: Dossier viser arkiveringsstatus.
