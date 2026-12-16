# 025 – Dokumentskabeloner for krav, der opfyldes i AI Governance

**Status:** Implementeret (fase 1: dokumenttype 1-4, fase 2: 5-8) · **Dato:** 15.12.2026

## Baggrund
22 krav ejes af AI Governance selv (`system_of_record: governance_store`), men kun fire kunne opfyldes ved at
udarbejde og godkende noget her: DPIA, DPIA-beslutningen, FRIA og art. 6(4). For de øvrige 18 sagde vejledningen
(specs/024) »udarbejd det her«, uden at der var en skabelon.

## Krav
- **FR-1** Nye dokumenttyper i `knowledge/artefacts/`, bygget som de eksisterende: udløses af kravene, forudfyldt fra
  registreringen, `[angiv …]` blokerer gennemgang og godkendelse, godkendelse sætter kravene til Implementeret med
  dokumentets id som henvisning (specs/024).

  | # | Dokumenttype | Opfylder | Fase |
  |---|---|---|---|
  | 1 | `scope` – Er det et AI-system? (konklusion: AI-system / ikke AI-system) | AIA-SCOPE-REVIEW | 1 |
  | 2 | `legal_basis` – Grundlagsnotat; afsnit vises kun, når de er relevante | GDPR-ART5-6, GDPR-ART10, GDPR-ART22-4, PEN-HEALTH-DATA, PEN-FAL3A, AIA-ART4A | 1 |
  | 3 | `deployer_input` – Inputdata og udbyderens oplysninger | AIA-ART26-4-D, AIA-ART26-9-D | 1 |
  | 4 | `employee_info` – Medarbejderinformation | AIA-ART26-7-D, PEN-HR | 1 |
  | 5 | `annex_iv` – Teknisk dokumentation (bilag IV) inkl. datastyring, tilsynsdesign og brugsanvisning | AIA-ART10, ART11, ART13, ART14-P | 2 |
  | 6 | `conformity` – Overensstemmelse og registrering (henviser til `annex_iv`) | AIA-ART43-49 | 2 |
  | 7 | `gpai` – GPAI-dokumentation | AIA-GPAI-PROVIDER | 2 |
  | 8 | `misuse_safeguards` – Misbrugsværn (konklusion: tilstrækkelige / ikke tilstrækkelige) | AIA-ART5-SYNTH-P | 2 |
- **FR-2** Fasttrack-agenter (Copilot Studio): behandlingsgrundlaget dækkes af platformen (`platform_coverage`
  `legal_basis` → GDPR-ART5-6), ligesom DPIA og fortegnelse.
- **FR-3** En test sikrer, at hvert krav, der ejes af AI Governance, har en skabelon eller er DPIA/DPIA-beslutning.
- **FR-4** Målsystemet `governance_store` vises som »AI Governance« i brugerfladen og rapporter.
- **FR-5** Brugervejledningen (Dokumenter, Roller) beskriver de nye dokumenter.

## Afgrænsning og åbne punkter
- En godkendt konklusion »ikke et AI-system« opfylder kravet om afklaring, men ændrer ikke klassifikationen:
  systemet behandles fortsat forsigtigt som AI-system. Opfølgning: lade konklusionen styre `ai_act.in_scope` som en
  registreret beslutning (som art. 6(3)), når Legal har godkendt fremgangsmåden.
- Bilag IV-dossieret dækker de krav, der ejes af AI Governance. Risikostyring (art. 9), logning (art. 12),
  nøjagtighed (art. 15) og overvågning efter markedsføring (art. 72) følges op i Decision Focus/ServiceNow og
  henvises der til i dossieret.
- Systemisk risiko for GPAI-modeller (art. 51/55) har intet faktum i klassifikationen; dokumentet beder om en
  stillingtagen.
