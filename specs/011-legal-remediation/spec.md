# 011 – Juridisk afhjælpning efter second-level review (fase 2)

Baggrund: uafhængig juridisk og teknisk gennemgang 12.12.2026 (fase 1) med 31 fund (R2-01 – R2-31).
Rapporten ligger uden for repoet. Denne feature retter fundene. Primærkilder er hentet og læst 12.12.2026:

- AI Act, konsolideret tekst 02024R1689-20260727 (inkl. forordning (EU) 2026/1744)
- GDPR (32016R0679), DORA (32022R2554)
- Datatilsynets liste efter GDPR art. 35(4) og WP248 rev.01 (dansk udgave, datatilsynet.dk)
- Forsikringsaftaleloven, LBK nr. 1237 af 9.11.2015 med LOV nr. 638 af 8.6.2016 (retsinformation.dk)
- Databeskyttelsesloven, LBK nr. 289 af 2024 (retsinformation.dk)
- EIOPA Opinion on AI governance and risk management, EIOPA-BoS-25-360 (6.8.2025)
- EIOPA Supervisory Statement on differential pricing practices in non-life insurance lines of business,
  EIOPA-BoS-23-076 (16.3.2023) – titel og anvendelsesområde fra eiopa.europa.eu

## Principper (ikke til forhandling)
1. Juridisk korrekthed går forud for at få tests til at bestå. En test ændres kun, når dens juridiske antagelse
   var forkert, og ændringen begrundes.
2. Bindende ret, tilsynsforventninger og intern politik holdes adskilt (`source_type`). Nuværende og fremtidige
   forpligtelser holdes adskilt (`applies_from`, `as_of`).
3. Manglende eller modstridende oplysninger giver aldrig stiltiende "overholdt". De giver en konservativ antagelse,
   et åbent punkt og en status, der ikke er `complete`.
4. Deterministisk: samme svar, beslutninger, `as_of` og vidensbase giver samme resultat.
5. Menneskelige juridiske beslutninger (art. 6(3)-undtagelse, DPIA-vurdering) registreres som styrede
   beslutninger med begrundelse, beslutningstager og tidspunkt i revisionssporet. De kan ikke sættes via svar.
6. Værktøjet er et governance-støtteværktøj. Det giver foreløbige konklusioner til kvalificerede personer.
   At tests består, betyder ikke, at et system overholder reglerne.

## Funktionelle krav

### FR-1 Nye forbud i art. 5(1)(ba)/(bb) (R2-01, R2-30)
- Nyt spørgsmål `synthetic_media`: genererer/redigerer systemet realistiske billeder, video eller lyd af personer?
  Svaret `edit_nonincreasing` (redigering, der ikke øger eksponering – art. 5(1b)) er ikke "manipulation".
- Udbyder (art. 5(1a)(a)): forbudt, hvis genereringen er tilsigtet formål (i), eller hvis den er forudsigelig og
  systemet mangler rimelige og tilstrækkelige sikkerhedsforanstaltninger (ii). Ukendt formål eller manglende
  dokumenterede foranstaltninger → `prohibited` med `ai_act.prohibition_pending_review` (juridisk vurdering).
- Idriftsætter (art. 5(1a)(b)): forbudt kun, når systemet bruges med det formål. Utilsigtet generering er ikke omfattet.
- Kan systemet generere sådant indhold uden at være forbudt, gælder `AIA-ART5-SYNTH` (udbyder: foranstaltninger;
  idriftsætter: brugspolitik og indberetning af misbrug).
- Forbuddene gælder fra 2.12.2026 (art. 113(3)(a)). Før denne dato vurderes de ikke som forbudte.
- Fasttracket får et stopspørgsmål om billeder, video eller lyd af personer.

### FR-2 Art. 6(3)-undtagelsen som styret beslutning (R2-02)
- `ai_act.art6_3_status`: `not_applicable` | `not_claimed` | `claimed` | `approved` | `rejected`.
- Kandidat kræver: bilag III, mindst én betingelse i art. 6(3), 2. afsnit, ingen profilering (effektiv værdi),
  `art6_3_material_influence = no` og en begrundelse for, at der ikke er væsentlig risiko (art. 6(3), 1. afsnit).
- Idriftsætter kræver desuden leverandørens art. 6(4)-dokumentation (`provider_art6_4_ref`) og registrering i
  EU-databasen (`provider_eu_db_ref`, art. 49(2)).
- Kandidat uden godkendelse = `claimed`: risikoklassen forbliver `high`, art. 6(4)-dokumentet udløses.
- Godkendelse er en styret beslutning (`decisions.art6_3`). Den bortfalder, hvis de svar, den bygger på, ændres.

### FR-3 Anvendelsesdatoer, overgangsregel og regelversion (R2-03, R2-31)
- Krav får `applies_from`, evt. `applies_until` og `transitional`. `derive(..., as_of)` sætter
  `applicability`: `current` | `future` | `not_applicable_transitional`. Fremtidige krav vises med "Gælder fra" og
  en forberedende kontrol.
- Art. 111(2): et højrisikosystem bragt i omsætning eller taget i brug før 2.12.2027 er kun omfattet, hvis designet
  ændres væsentligt fra denne dato. Ukendt ændring → omfattet. Anvendt overgangsregel → juridisk vurdering.
- Klassifikationen gemmer `as_of` og `rule_version` (hash af `knowledge/`). Et krav, hvis definition er ændret,
  efter dets status blev sat, markeres "skal genbekræftes".
- Tidslinjen er verificeret mod EU-Tidende/konsolideret tekst.

### FR-4 DPIA i fire lag (R2-04 – R2-11)
1. Art. 35(3)(a)-(c) med de fulde betingelser (effektiv profilering, systematisk og omfattende vurdering;
   følsomme oplysninger i stort omfang; overvågning af offentligt tilgængeligt område i stort omfang).
2. Datatilsynets liste (art. 35(4)), punkt 1-8, med kilde og hentedato.
3. WP248's ni kriterier med vægt (`strong`/`normal`). "Sårbare registrerede" følger WP248's tekst, der nævner ansatte.
   "Ny teknologi" afhænger af teknologiens modenhed i organisationen.
4. Vurdering: `required` | `presumed_required` | `judgement_required` | `not_indicated`. Alt andet end `required`
   kræver en dokumenteret beslutning fra den dataansvarlige (`decisions.dpia_screening`) med DPO-rådgivning.
- AI Act art. 26(9) er ikke et DPIA-grundlag. Intern politik (højrisiko-AI → DPIA) vises særskilt som intern politik.
- Stort omfang vurderes ud fra antal, andel, varighed og følsomhed (intern metode).

### FR-5 Roller, hændelser, art. 50, art. 86 (R2-12 – R2-15)
- `ai_act.roles`: provider, deployer, downstream_provider, gpai_provider.
- Ændring af købt system er et valg: ingen/konfiguration, væsentlig ændring, ændret formål, ved ikke.
  Ved ikke → udbyder antaget + åbent punkt.
- Krav opdelt på udbyder (art. 12, 14, 16, 25(4), 72, 73) og idriftsætter (art. 26(1)-(2), (5), (6), (7), (9),
  (11), art. 86). Hændelsespligt er en regel (`knowledge/rules/incidents.yaml`), ikke et boolesk felt.
- Art. 50 opdelt i 50(1), 50(2), 50(3), 50(4) og kontrol af leverandørens overholdelse for idriftsættere.

### FR-6 DORA-omfang (R2-16)
- Art. 5-6 på enhedsniveau for alle systemer; art. 12 og 24 for alle; art. 11 og 24(6) for kritiske funktioner;
  art. 28 for alle tredjepartsaftaler, art. 28(8) exitstrategi kun for kritiske funktioner; art. 30(2) for alle
  IKT-aftaler, art. 30(3) for kritiske funktioner.

### FR-7 Solvens II-outsourcing (R2-17)
- Outsourcing vurderes særskilt (`sii_outsourcing`, `sii_critical_function`) og kobles ikke til DORA's kritiske funktion.

### FR-8 Konsistens og status (R2-18)
- `consistency_checks` i YAML med konservativ antagelse. Klassifikationen får `status`:
  `complete` | `pending_answers` | `inconsistent` | `pending_legal_review`, og `issues`.
- Synkronisering og godkendelser blokeres, når status er `inconsistent`.

### FR-9 GDPR art. 22 (R2-19)
- Ny `output_determining`. Art. 22 gælder ved fuldt automatiseret afgørelse eller, når output er afgørende for
  udfaldet (C-634/21 SCHUFA). Ny `GDPR-ART22-4` ved art. 22 og følsomme oplysninger (art. 9(2)(a) eller (g);
  databeskyttelsesloven § 7, stk. 4).

### FR-10 DPIA-risikovurdering og godkendelse (R2-20, R2-21)
- Foreslåede risici har ingen score – kataloget viser kun "typisk niveau". Skala defineres i YAML.
- Forudgående høring (art. 36) afgøres af den dataansvarlige (`residual_high_risk`); scoren advarer kun.
- DPO rådgiver; den dataansvarlige godkender. Godkenderen må ikke være DPO'en.

### FR-11 Pension og forsikring (R2-22 – R2-26)
- `PEN-GENDER` (bindende) og `PEN-FAIR-PRICING` (tilsynsforventning – analogi for liv; direkte for sundhed/skade).
- `PEN-EIOPA-AI` kun for forsikringsværdikæden og ikke for forbudte/højrisiko-systemer (udtalelsens pkt. 2.6).
- IDD opdelt: art. 20 (krav og behov), art. 30 (kun forsikringsbaserede investeringsprodukter), dansk god skik.
- FAL § 3 a gælder "i forbindelse med eller efter" aftaleindgåelse – også skadesbehandling. Ny `PEN-FAL3B`.
- Art. 9-grundlaget skal angives (`art9_basis`); ingen standard.

### FR-12 Kildetyper og sporbarhed (R2-27, R2-28, R2-29, R2-31)
- Hvert krav har `source_type` og `verification`. Bindende krav har CELEX/ELI/retsinformation-reference.
- `AIA-ART4` med den nye ordlyd; ny `AIA-ART4A` (adgangsgrundlag, ikke pligt).
- Bilag III: `biometric_verification` (ikke bilag III), `biometric_categorisation` (1(b)), `feeds_annex_iii_decision`.
- `docs/traceability.md` genereres fra YAML (lovkilde → fortolkning → spec → implementering → test).

## Uden for scope
Adgangsstyring og funktionsadskillelse (rollebaseret login), forankring af hash-kæden og juridisk validering af
vidensbasen. De er forudsætninger for at bruge værktøjet som revisionsbevis.
