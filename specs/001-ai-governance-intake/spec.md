# Feature Specification: AI Governance – intake, klassifikation og integration

**Feature Branch**: `001-ai-governance-intake`
**Created**: 2026-12-08
**Status**: Draft
**Input**: "AI Governance-løsning, der sikrer overholdelse af relevante regulatoriske krav for en finansiel
virksomhed (EU AI Act, DORA m.fl.). ServiceNow til ITSM, Decision Focus til GRC og ARIS til
processtyring. Agent-setup skal prompte for – eller indhente – relevante data til indlejring i de
forskellige løsninger, og selv holde resten."

## User Scenarios & Testing *(mandatory)*

### User Story 1 – Registrér et AI-system via guidet samtale (Priority: P1)
En systemejer registrerer et nyt eller eksisterende AI-system. Agenten stiller kun de relevante
spørgsmål, henter først kendte oplysninger fra ServiceNow/ARIS/Decision Focus og beder brugeren
bekræfte dem.

**Why this priority**: Uden et komplet AI-inventar kan intet andet krav opfyldes (AI Act art. 4, 26; DORA art. 8).

**Independent Test**: Start en intake, besvar spørgsmålene; systemet gemmes med alle påkrævede svar og et revisionsspor.

**Acceptance Scenarios**:
1. **Given** et nyt system, **When** brugeren angiver anskaffelse "SaaS", **Then** spørges der om leverandør og kontraktreference; ved "udviklet internt" gør der ikke.
2. **Given** at systemet findes som CI i ServiceNow, **When** intake starter, **Then** navn, ejer og forretningsservice forudfyldes som *ubekræftede* og brugeren bedes bekræfte.
3. **Given** et ugyldigt svar, **When** det registreres, **Then** afvises det med forklaring og intet gemmes.

### User Story 2 – Deterministisk klassifikation og afledte krav (Priority: P1)
Compliance ser for hvert system AI Act-risikoklasse, rolle (udbyder/idriftsætter), DORA-kritikalitet,
GDPR-udløsere, governance-niveau og den komplette liste af gældende krav med begrundelse.

**Independent Test**: Indlæs referencescenarier og verificér klassifikation og krav.

**Acceptance Scenarios**:
1. **Given** kreditscoring af forbrugere med profilering, **Then** risikoklasse = high (bilag III 5(b)), FRIA (art. 27), DPIA og CCD2 art. 18 gælder.
2. **Given** kundeservice-chatbot på en GPAI-model fra SaaS-leverandør, **Then** risikoklasse = limited (art. 50), GPAI-deployer-krav og DORA art. 28 gælder.
3. **Given** at "social scoring" er angivet, **Then** risikoklasse = prohibited og et kritisk stop-krav oprettes.
4. **Given** bilag III-anvendelse med art. 6(3)-betingelse og ingen profilering, **Then** systemet er ikke højrisiko, men dokumentationskravet AIA-ART6-4 gælder.
5. **Given** "ved ikke" om kritisk funktion, **Then** systemet behandles som kritisk og et åbent punkt oprettes.

### User Story 3 – Indlejring i ServiceNow, Decision Focus og ARIS (Priority: P2)
Governance-teamet ser præcis, hvad der vil blive skrevet til hvert målsystem, og kan derefter synkronisere.

**Independent Test**: `plan` viser payloads; `sync --apply` mod test-instans opretter/opdaterer poster; uændrede payloads springes over.

**Acceptance Scenarios**:
1. **Given** et klassificeret system, **When** plan for ServiceNow køres, **Then** indeholder payload kun felter fra datamappingen (fx ingen DPIA-detaljer eller begrundelser).
2. **Given** Decision Focus, **Then** eksporteres aktiv + én kravvurdering pr. gældende krav (fil eller API).
3. **Given** ARIS, **Then** eksporteres anvendelsessystemtype med attributter, proceslinks og påkrævede kontrolpunkter (menneskeligt tilsyn, manuel fallback).

### User Story 4 – Dossier og revisionsspor (Priority: P2)
Revision/tilsyn kan få et samlet dossier pr. system og verificere, at revisionssporet ikke er manipuleret.

**Acceptance Scenarios**:
1. **Given** et system, **When** rapport genereres, **Then** indeholder den svar (med kilde/bekræftelse), klassifikation med begrundelser, krav med status, åbne punkter og målsystem-referencer.
2. **Given** en manuelt ændret hændelse i databasen, **When** revisionssporet verificeres, **Then** rapporteres bruddet.

### User Story 5 – Statusopfølgning på krav (Priority: P3)
Kontrolejere opdaterer status pr. krav (open/in_progress/implemented/not_applicable); status bevares ved genklassifikation.

### Edge Cases
- Svar afgives i vilkårlig rækkefølge (fx leverandør før anskaffelsesform) → svar bevares, men indgår først, når det er relevant.
- Anskaffelsesform ændres → irrelevante svar udelades fra klassifikationen og logges.
- Klassisk statistisk model → behandles som AI-system med åbent punkt om scope-afklaring.
- Målsystem utilgængeligt → sync fejler for det mål uden at påvirke store; kan genkøres.
- Ingen Anthropic-adgang → regelbaseret intake (uden LLM) fungerer fuldt ud.

## Requirements *(mandatory)*

### Functional Requirements
- **FR-001**: Systemet SKAL vedligeholde et AI-inventar med unikt id, versionering og revisionsspor.
- **FR-002**: Systemet SKAL styre intake via et versioneret spørgeskema med betingede spørgsmål.
- **FR-003**: Systemet SKAL kunne forudfylde svar fra ServiceNow, ARIS og Decision Focus og markere dem ubekræftede.
- **FR-004**: Systemet SKAL validere og normalisere svar efter spørgsmålstype.
- **FR-005**: Systemet SKAL klassificere deterministisk efter EU AI Act (scope, rolle, risikoklasse, GPAI, art. 6(3)), DORA (CIF, tredjepart), GDPR (personoplysninger, art. 22, DPIA) og sektorregler.
- **FR-006**: Hver klassifikationskonklusion SKAL have begrundelse og retskildehenvisning.
- **FR-007**: Systemet SKAL aflede gældende krav fra en YAML-vidensbase og bevare kravstatus ved genberegning.
- **FR-008**: Systemet SKAL fastsætte governance-niveau (1-3) og revurderingsinterval.
- **FR-009**: Systemet SKAL bygge payloads til ServiceNow, Decision Focus og ARIS udelukkende ud fra datamappingen.
- **FR-010**: Synkronisering SKAL være dry-run som standard, idempotent (payload-hash) og logge resultat.
- **FR-011**: Systemet SKAL tilbyde fil-eksport (JSON/CSV) for målsystemer uden API-adgang.
- **FR-012**: Systemet SKAL generere et dossier (Markdown) pr. system.
- **FR-013**: Revisionssporet SKAL være hash-kædet og verificerbart.
- **FR-014**: En Claude-baseret samtaleagent SKAL kunne gennemføre intake via værktøjer (spørgsmål, registrering, opslag, klassifikation) og må ikke selv fastsætte klassifikationen.
- **FR-015**: Der SKAL findes en regelbaseret intake uden LLM.
- **FR-016**: Svar SKAL kunne importeres fra YAML (bulk/migration).

### Key Entities
- **AISystem**: id, version, svar, klassifikation, krav, eksterne referencer.
- **Answer**: værdi, kilde (user/servicenow/aris/decision_focus/import/agent_inferred), bekræftet, note, tidspunkt.
- **Classification**: fakta, begrundelser, governance-niveau, revurderingsinterval, åbne punkter.
- **Requirement** (vidensbase) / **Obligation** (gældende for system): reference, kontrol, evidens, ejer-system, status.
- **AuditEvent**: seq, tid, aktør, handling, payload, prev_hash, hash.
- **SyncState**: system, mål, ekstern id, payload-hash, tidspunkt.

## Success Criteria *(mandatory)*
- **SC-001**: Et typisk system kan registreres på under 20 minutter.
- **SC-002**: 100 % af referencescenarierne klassificeres korrekt (automatiske tests).
- **SC-003**: 0 felter uden for datamappingen sendes til målsystemer (test).
- **SC-004**: Ethvert manipuleret revisionsspor opdages.
- **SC-005**: Gentagen sync uden ændringer giver 0 skrivninger.

## Assumptions
- Virksomheden er en finansiel enhed omfattet af DORA, tilsyn: Finanstilsynet.
- ServiceNow Table API er tilgængelig; CMDB-felter `u_*` oprettes af ServiceNow-teamet.
- Decision Focus' API-detaljer kendes ikke endnu → fil-eksport som standard, generisk REST-adapter konfigurerbar.
- ARIS-endpoints/metamodel verificeres mod jeres ARIS-version; fil-eksport som fallback.
- Anvendelsesdatoer for AI Act højrisiko kan blive ændret (Digital Omnibus) – håndteres i `timeline.yaml`.
