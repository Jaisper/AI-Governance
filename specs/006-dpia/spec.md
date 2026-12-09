# Feature Specification: DPIA – screening og konsekvensanalyse

**Feature Branch**: `006-dpia` | **Created**: 2026-12-08 | **Status**: Implemented
**Input**: "Kan vi vurdere hvornår der skal laves en DPIA – og i så fald oprette en sådan med påkrævet indhold"

## Kontekst
GDPR art. 35 kræver en konsekvensanalyse (DPIA), når en behandling sandsynligvis indebærer høj risiko.
Hidtil blev `gdpr.dpia_required` afledt af få, hardkodede udløsere. Nu:
1. **Screening** efter art. 35(3), EDPB's ni kriterier (WP248 rev.01: to eller flere ⇒ DPIA) og AI Act art. 26(9) –
   som data i `knowledge/gdpr/dpia.yaml` med begrundelse og hjemmel pr. kriterium.
2. **DPIA-dokument** med indholdet fra art. 35(7)(a)-(d) samt DPO-rådgivning (35(2)), de registreredes synspunkter
   (35(9)), restrisiko og forudgående høring (art. 36), godkendelse og revurdering (35(11)) – udfyldt på forhånd fra
   registreringen og et risikokatalog.

## User Stories
### US1 – Er der krav om DPIA? (P1)
1. **Given** et AI-system med personoplysninger, **Then** vises hvert af de ni kriterier som opfyldt/ikke opfyldt med begrundelse.
2. **Given** ≥ 2 kriterier eller et art. 35(3)-tilfælde eller højrisiko-AI med personoplysninger, **Then** er DPIA påkrævet.
3. **Given** ét kriterium, **Then** er DPIA ikke påkrævet, men screeningen skal dokumenteres (GDPR-DPIA-SCREEN).
4. **Given** antal registrerede er uoplyst, **Then** antages stor skala (konservativt) og der oprettes et åbent punkt.

### US2 – Opret DPIA (P1)
1. **When** jeg opretter en DPIA, **Then** er beskrivelse, formål, datastrøm, tilsyn og overvågning udfyldt fra svarene,
   og risici er foreslået ud fra screeningen (fx diskrimination, fejl i afgørelser, brud på helbredsdata, tredjelandsoverførsel).
2. **Then** kan jeg redigere afsnit og risici (sandsynlighed/konsekvens før og efter foranstaltninger).
3. **When** jeg sender til DPO og senere godkender, **Then** kræves at alle påkrævede afsnit er udfyldt, risici har restrisiko,
   og DPO-rådgivning er noteret. Høj restrisiko ⇒ krav om forudgående høring af Datatilsynet (art. 36) markeres.
4. **When** DPIA'en godkendes, **Then** sættes GDPR-ART35 til "implementeret", revurderingsdato fastsættes, og alt logges.
5. **Then** kan DPIA'en eksporteres som Markdown og indgår i dossieret; status sendes til Decision Focus.

## Requirements
- **FR-601** Screening som data (`knowledge/gdpr/dpia.yaml`); fakta `gdpr.dpia_criteria`, `gdpr.dpia_required`, `gdpr.dpia_mandatory_basis`.
- **FR-602** Nye spørgsmål: `data_subject_count`, `data_combination`.
- **FR-603** `AISystem.dpia` med afsnit, risici, status (draft → dpo_review → approved), DPO-rådgivning, godkendelse.
- **FR-604** API: `GET/POST/PATCH /api/systems/{id}/dpia`, `POST …/dpia/status`, `GET …/dpia.md`; ruter også i `dispatch` (demo).
- **FR-605** UI: DPIA-kort i Vurdering og egen DPIA-side (screening + editor + godkendelse + eksport).
- **FR-606** Arkiverede systemer: DPIA skrivebeskyttet.

## Afgrænsning
Datatilsynets liste over behandlinger, der altid kræver DPIA, skal verificeres af DPO og tilføjes som kriterier (markeret i YAML).

## Ændring (2026-12-09): kriteriet "ny teknologi" indsnævret
AI tæller kun som ny teknologi (WP248 kriterium 8), når output bruges om eller over for enkeltpersoner
(`affects_natural_persons` er ja eller ubesvaret). Modeller på segmentniveau (fx levetidsmodellen) opfylder derfor
ikke kriteriet alene ved at være AI. Fortolkningen skal bekræftes af DPO.
