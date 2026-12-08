# Feature Specification: Webbrugerflade med regulatorisk flow

**Feature Branch**: `002-web-ux`
**Created**: 2026-12-08
**Status**: Draft
**Input**: "Lav fed UX – godt og logisk flow ift. de forskellige regulatoriske områder og systemer."

## Designidé
Brugerfladen følger det samme forløb som governance-processen:

```
Indsaml (Registrering)  →  Vurdér (Regulatorisk vurdering)  →  Indlejr (Integration)  →  Dokumentér (Dossier)
```

To ting er synlige hele vejen:
1. **Hvilket regulatorisk område** et svar påvirker (EU AI Act, DORA, GDPR, Sektor) – farvekodet.
2. **Hvor data lander** (ServiceNow, Decision Focus, ARIS eller kun governance-store) – farvekodet.

## User Scenarios & Testing *(mandatory)*

### User Story 1 – Porteføljeoverblik (P1)
Som AI-governance-ansvarlig vil jeg se hele AI-inventaret med risikoprofil, fuldstændighed, kravfremdrift og
synkroniseringsstatus pr. målsystem, så jeg ved, hvor der skal handles.

**Acceptance Scenarios**:
1. **Given** flere systemer, **Then** vises nøgletal (i alt, højrisiko/forbudt, DORA-kritiske, åbne krav, ufuldstændige) og en tabel med risikobadge, governance-niveau, fuldstændighed, kravfremdrift og status for ServiceNow/Decision Focus/ARIS.
2. **When** jeg filtrerer på risikoklasse eller søger på navn, **Then** opdateres tabellen straks.
3. **When** jeg klikker på et system, **Then** åbnes det på det trin, hvor der mangler noget (registrering hvis ufuldstændig, ellers vurdering).

### User Story 2 – Guidet registrering med live regulatorisk billede (P1)
Som systemejer vil jeg registrere et AI-system trin for trin og løbende se, hvad mine svar betyder.

**Acceptance Scenarios**:
1. **Given** trinnet "Identifikation", **Then** kan jeg søge systemet i ServiceNow og forudfylde; forudfyldte svar er markeret "Hentet fra ServiceNow" med en Bekræft-knap.
2. **When** jeg besvarer et spørgsmål, **Then** gemmes det automatisk, betingede spørgsmål vises/skjules, og panelet "Regulatorisk billede" (AI Act-klasse, DORA, GDPR, governance-niveau, åbne punkter) opdateres.
3. **Given** ethvert spørgsmål, **Then** viser det chips for påvirkede områder og målsystemer samt "Hvorfor spørger vi?".
4. **Given** trinlisten, **Then** viser hvert trin fremdrift (besvaret/påkrævet) og hvilke områder trinnet dækker.
5. **When** alle påkrævede svar er givet, **Then** tilbydes "Se vurdering".
6. **When** jeg åbner Assistenten, **Then** kan jeg føre samtale med Claude-agenten, og formularen opdateres med de svar, agenten registrerer. Er agenten ikke konfigureret, forklares det venligt.

### User Story 3 – Regulatorisk vurdering pr. område (P1)
Som Compliance vil jeg se konklusioner og krav organiseret efter regulering.

**Acceptance Scenarios**:
1. **Then** vises en konklusionsbanner (risikoklasse i klart sprog, rolle, governance-niveau, revurderingsinterval) og åbne punkter.
2. **Then** vises et kort pr. område med konklusioner + hjemmel og kravfremdrift.
3. **Then** vises krav grupperet efter område med kontrol, evidens, ejer-system og redigerbar status; filtrerbar på ejer-system.
4. **Then** vises relevante frister.

### User Story 4 – Integration: hvad lander hvor (P1)
Som governance-team vil jeg se præcist, hvilke felter der sendes til hvert system, og synkronisere bevidst.

**Acceptance Scenarios**:
1. **Then** vises fire kolonner: ServiceNow, Decision Focus, ARIS og Governance-store, hver med formål og feltliste i læsbar form.
2. **Then** viser hver målkolonne status: aldrig synkroniseret / ajour / ændret siden sidste sync.
3. **When** jeg vælger Synkronisér, **Then** vises en bekræftelsesdialog med antal felter og målsystem, før der skrives.
4. **When** et mål ikke er konfigureret, **Then** vises fejl i kolonnen uden at påvirke de andre.

### User Story 5 – Dossier og revisionsspor (P2)
**Acceptance Scenarios**:
1. **Then** vises alle svar med kilde og bekræftelse, systemets revisionsspor og download af dossier (Markdown).
2. **Then** kan revisionssporets integritet verificeres fra brugerfladen.

### User Story 6 – Kravbibliotek (P3)
Som Compliance vil jeg se alle krav i vidensbasen grupperet efter regulering og antal systemer, de gælder for.

### Edge Cases
- Tomt inventar → venlig tom-tilstand med "Registrér første AI-system".
- Ugyldigt svar → fejl vises ved feltet; intet gemmes.
- Brugeren rydder et svar → svaret fjernes og logges.
- Forbudt praksis → rød banner på alle sider for systemet.

## Requirements *(mandatory)*
- **FR-101**: JSON-API over `GovernanceService` (ingen forretningslogik i UI).
- **FR-102**: Spørgsmål og trin har metadata `informs` (områder) og `sync_to` (målsystemer) i vidensbasen.
- **FR-103**: Autosave pr. felt; svaret returnerer opdateret tilstand (relevante spørgsmål, fuldstændighed, klassifikation).
- **FR-104**: Synkronisering fra UI kræver eksplicit bekræftelse.
- **FR-105**: Al brugertekst escapes (ingen HTML-injektion).
- **FR-106**: Ingen eksterne CDN'er eller build-trin; virker offline i virksomhedsnetværk.
- **FR-107**: Aktør i revisionssporet tages fra header `X-Remote-User` (sat af SSO-proxy) eller miljøvariabel; ellers "web".
- **FR-108**: Tastatur-navigerbar, tydelige fokusmarkeringer, farver suppleret af tekst.
- **FR-109**: Svar kan ryddes (registreres i revisionssporet).

## Success Criteria
- **SC-101**: En ny bruger kan registrere eksempel-chatbotten uden vejledning.
- **SC-102**: Fra et svar ændres til panelet er opdateret: < 500 ms lokalt.
- **SC-103**: Alle API-endpoints dækket af tests.

## Assumptions
- Autentificering håndteres af reverse proxy/SSO foran appen (uden for scope).
- Én bruger redigerer et system ad gangen (ingen samtidighedskonflikt-håndtering i v1).
