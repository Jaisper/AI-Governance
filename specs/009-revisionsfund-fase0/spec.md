# 009 – Revisionsfund, fase 0

Kilde: uafhængig revision 12.12.2026 (`AI-Governance-audit-2026-12-12.md`, ikke i repo). Fase 0 = fund, der
kan give et falsk grønt lys, og som skal rettes før enhver brug ud over demo.

Fortolkningerne nedenfor er **bedste faglige vurdering** – ikke juridisk validering. De ligger som data i
`knowledge/rules/classification.yaml`, så Compliance kan ændre dem uden kodeændring.

## Krav
- **FR-1 (F-01) Indbygget profilering.** Bilag III pkt. 4(a), 4(b) og 5(c) indebærer vurdering af personlige
  forhold (GDPR art. 4(4)) og behandles altid som profilering. Art. 6(3)-undtagelsen kan derfor ikke anvendes
  på dem, uanset svaret på `profiling`. Et modstridende svar giver et åbent punkt.
- **FR-2 (F-02) Undtagelsen er udbyderens.** Er virksomheden ikke udbyder, kræver art. 6(3)-undtagelsen, at
  leverandøren har dokumenteret vurderingen efter art. 6(4) og registreret systemet (art. 49(2)) – nyt
  spørgsmål `provider_art6_4`. Ellers er systemet højrisiko, og der oprettes et åbent punkt.
- **FR-3 (F-03) Krydstjek mod forbud.** Anvendelsesområder kontrolleres mod art. 5 efter en tabel i YAML.
  Første regel: følelsesgenkendelse, der rammer medarbejdere eller jobkandidater, er forbudt (art. 5(1)(f)),
  medmindre det udelukkende sker af medicinske eller sikkerhedsmæssige grunde (nyt spørgsmål
  `emotion_medical_safety`); undtagelsen giver højrisiko og et åbent punkt om juridisk godkendelse.
- **FR-4 (F-04) Ingen tavse grønne standardsvar.**
  - Er `prohibited_practices` eller `use_cases` ubesvaret, er risikoklassen `undetermined` ("Ikke fastlagt"),
    governance-niveau 1.
  - Ubesvaret `personal_data` → personoplysninger antages; ubesvaret `special_categories` → følsomme antages.
  - Ubesvarede svar om berørte personer/afgørelse/virkning → art. 22 antages.
  - Ubesvaret `interacts_with_persons`/`generates_content` → gennemsigtighedspligt antages.
  - Hver antagelse giver et åbent punkt.
  - Synkronisering til målsystemer (`apply`) afvises, så længe påkrævede svar mangler eller er ubekræftede.
- **FR-5 (F-13) Eksterne tjenester.** Nyt spørgsmål `external_services` for alle anskaffelsesformer;
  `vendor` vises også, når det er besvaret ja. Ja eller ubesvaret (for egenudvikling/open source) → IKT-
  tredjepartsleverandør (DORA art. 28), med åbent punkt ved ubesvaret.
- **FR-6 (F-06) Tidslinje.** Opdateres efter forordning (EU) 2026/1744 (Digital Omnibus on AI) ud fra
  sekundære kilder; alle berørte datoer forbliver `verify: true` med kildeangivelse, indtil EU-Tidende er
  læst. Art. 4-kravet tilpasses den ændrede ordlyd.

## Uden for fase 0
F-05, F-07–F-12, F-15–F-30 (fase 1–2 i revisionens køreplan).
