# Feature Specification: Tilpasning til pensionsselskab

**Feature Branch**: `003-pensionsselskab`
**Created**: 2026-12-08
**Status**: Draft
**Input**: "Den skal laves til et pensionsselskab."

## Kontekst
Målgruppen er et dansk pensionsselskab (livsforsikringsselskab/tværgående pensionskasse under Finanstilsynet).
Kerneforretningen er pensionsopsparing med forsikringsdækninger (død, tab af erhvervsevne (TAE), kritisk
sygdom, sundhedsordning), pensionsrådgivning, udbetalinger og investering af pensionsmidler.

Det ændrer det regulatoriske billede markant i forhold til en bank:
- **EU AI Act bilag III pkt. 5(c)** – risikovurdering og prisfastsættelse i liv- og sundhedsforsikring – er
  *den* centrale højrisiko-kategori (helbredsvurdering ved tegning, TAE-/sundhedsdækninger).
- **Solvens II** (governance-system, risikostyring/ORSA, aktuarfunktion, outsourcing, prudent person) og
  **EIOPA's Opinion om AI-governance (2025)** gælder for *alle* AI-systemer, også dem der ikke er højrisiko.
- **IDD** (rådgivning, egnethed, produktgodkendelse) og **forsikringsaftaleloven** (bl.a. § 3 a om arvelige
  egenskaber og slægtninges sygdomme) er sektorspecifikke.
- **Helbredsoplysninger** (GDPR art. 9) er hverdag – i tegning, TAE-sager og sundhedsordninger.
- Bankspecifikke regler (EBA-kreditretningslinjer, CCD2, CRR, MiFID II) er ikke relevante.

## User Scenarios & Testing *(mandatory)*

### User Story 1 – Pensionsrelevante anvendelsesområder (P1)
Som systemejer i et pensionsselskab vil jeg vælge mellem anvendelsesområder, jeg kender fra min hverdag.

**Acceptance Scenarios**:
1. **Given** spørgsmålet om anvendelse, **Then** tilbydes bl.a. helbredsvurdering ved tegning, TAE-sagsbehandling, sundhedsordning, pensionsrådgivning, aktuarmodeller, investering, svindel, hvidvask, kundeservice – og ikke kreditvurdering.
2. **Given** tegning eller skadesbehandling, **Then** spørges der om hvilke dækninger (død, TAE, kritisk sygdom, sundhed, ren opsparing).
3. **Given** helbredsvurdering ved tegning, **Then** spørges der om arvelige egenskaber/slægtninges sygdomme indgår.
4. **Given** aktuar-/investeringsmodel, **Then** spørges der om påvirkning af hensættelser/solvens.
5. **Then** spørges der om hvilken Solvens II-nøglefunktion der fører tilsyn med modellen.

### User Story 2 – Pensionsspecifik klassifikation og krav (P1)
**Acceptance Scenarios**:
1. **Given** helbredsvurdering ved tegning af TAE/livsdækning, **Then** højrisiko (bilag III 5(c)), FRIA, DPIA og krav om fair prisfastsættelse og FAL § 3 a-kontrol.
2. **Given** tegning kun for ren opsparing (ingen risikodækning), **Then** ikke bilag III 5(c).
3. **Given** tegning hvor dækninger ikke er oplyst, **Then** konservativt 5(c) + åbent punkt.
4. **Given** arvelige egenskaber/slægtninges sygdomme indgår, **Then** kritisk krav (FAL § 3 a) og åbent punkt.
5. **Given** TAE-sagsbehandling med beslutningsstøtte, **Then** ikke bilag III, men krav om menneskelig vurdering af afslag, begrundelse og klageadgang, DPIA (helbred) og EIOPA-principper.
6. **Given** pensionsrådgivning, **Then** IDD-krav (behov/egnethed, dokumentation).
7. **Given** aktuarmodel, der påvirker hensættelser, **Then** aktuarfunktion og datakvalitet (Solvens II art. 48, 82).
8. **Given** ethvert AI-system, **Then** Solvens II-governance og EIOPA-AI-principper gælder.
9. **Then** ingen bankkrav (EBA LOM, CCD2, CRR, MiFID II) i vidensbasen.

### User Story 3 – Brugerfladen taler pension (P2)
1. **Then** vises selskabets navn fra organisationsprofilen i topbjælken.
2. **Then** hedder sektorområdet "Pension & forsikring" med tilhørende flag (tegning, TAE/skader, rådgivning, aktuar, investering, hvidvask, HR, FAL § 3 a).
3. **Then** er eksempler/referencescenarier pensionsrelevante.
4. **Then** forklarer assistenten pensionsbegreber (TAE, dækninger, nøglefunktioner).

## Requirements
- **FR-301**: Organisationsprofil (`organisation` i settings) med navn og type; vises i UI.
- **FR-302**: Spørgeskema med pensionsrelevante anvendelser og nye spørgsmål: `insurance_lines`, `genetic_family_history`, `affects_provisions`, `key_function`.
- **FR-303**: Klassifikation: bilag III 5(c) afledt af tegning + dækninger; nye fakta `use.underwriting`, `use.claims`, `use.pension_advice`, `use.actuarial`, `use.investment`, `use.aml`, `use.hr`, `use.marketing`, `sii.provisions_impact`, `dk.fal3a_risk`.
- **FR-304**: Vidensbase `pension.yaml` erstatter `financial_sector.yaml`.
- **FR-305**: Datamapping: dækninger og nøglefunktion til Decision Focus; nøglefunktion som kontrolejer.
- **FR-306**: Referencescenarier: TAE-helbredsvurdering, TAE-sagsbehandling, pensionsrådgiver-chat, levetidsmodel.

## Success Criteria
- **SC-301**: Alle referencescenarier klassificeres som forventet (tests).
- **SC-302**: Vidensbasens konsistenstests består (ingen ukendte fakta, ingen bankkrav).

## Assumptions
- Selskabet er omfattet af Solvens II-reglerne i lov om finansiel virksomhed. Pensionskasser under IORP II-reglerne er ikke dækket i denne version.
- Referencer til EIOPA-dokumenter, FAL og god skik skal verificeres af Compliance (markeret i vidensbasen).
