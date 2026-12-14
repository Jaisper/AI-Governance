# 016 – Afhjælpning efter review af TIA og TPA

Grundlag: review 14.12.2026 (fund R5-01 – R5-07). Rapporten ligger uden for repoet.

## Krav
- **FR-1 Konservative overførselssvar (R5-02, R5-05):**
  - Et ubesvaret eller "ved ikke"-svar på `third_country_access` giver antaget overførsel, en TIA og et manglende
    svar (`third_country_access_unclear`), så status er *Afventer svar*.
  - Uoplyst `hosting` ved personoplysninger gør det samme (`hosting_unclear`).
  - Faktum `gdpr.transfer_unclear` får art. 30-linjen til at sige "Uafklaret".
  - Spørgsmålet stilles efter samme leverandørbegreb som DORA: købt eller SaaS, leverandør eller ekstern tjeneste.
- **FR-2 Udrulningssikre godkendelser (R5-01):** En godkendelse gemmer de værdier, den bygger på
  (`approved_values`). Ændrede værdier gør den forældet. Nye skabelonreferencer gør den kun forældet, hvis de ændrer
  det forudfyldte indhold i de afsnit, der bruger dem. Godkendelser med kun et hash bevares, hvis hashet passer, eller
  hvis det godkendte indhold svarer til den aktuelle forudfyldning. Ellers bliver de forældede. Foreløbig gyldighed
  (specs/014 FR-1) gælder fortsat.
- **FR-3 Struktureret konklusion (R5-03):** Dokumenttyper kan have `outcome` med udfald, der opfylder kravet eller ej:
  - TIA: permitted, permitted_with_measures, not_permitted.
  - TPA: approved, approved_with_conditions, rejected.

  Konklusionen skal vælges før godkendelse og logges. Et negativt udfald opfylder ikke kravet og giver et
  legal_review-punkt (`outcome.<type>`).
- **FR-4 Art. 49-beslutning (R5-04):** Ny beslutningstype `gdpr_art49` (godkendt/afvist), bundet til placering,
  adgang, leverandør, formål og følsomme oplysninger. Faktum `gdpr.art49_status`. En afvisning giver et
  legal_review-punkt.
- **FR-5 Genvurdering (R5-06):**
  - `review_months` på dokumenttypen; TIA revurderes mindst hvert år.
  - TPA'en har afsnittet "Aftalens status" (er aftalen indgået – i så fald en efterfølgende vurdering).
- **FR-6 Verifikation (R5-07):** Ingen kodeændring. Efterslæbet og SCC-antagelsen for Microsoft er beskrevet i
  rapporten til Legal/DPO.
