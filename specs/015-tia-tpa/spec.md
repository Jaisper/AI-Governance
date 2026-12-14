# 015 – TIA og leverandørvurdering (TPA) – kun når de er relevante

Grundlag: ønske fra brugeren 14.12.2026 ("Skal der ikke kunne laves TIA og TPA? … men kun hvis relevante").

## Krav
- **FR-1 TIA:** To nye spørgsmål i datasektionen:
  - `third_country_access` (ja/nej/ved ikke): stilles kun ved personoplysninger, data i EU eller eget datacenter og
    en ekstern leverandør eller tjeneste.
  - `transfer_mechanism` (tilstrækkelighed/SCC/BCR/art. 49/ved ikke): stilles kun, når en overførsel er mulig.

  Fakta `gdpr.third_country_transfer` og `gdpr.tia_required`. Uafklaret placering eller adgang antages at være en
  overførsel. En TIA kræves ved SCC, BCR eller uafklaret grundlag – ikke ved tilstrækkelighedsafgørelse. Art.
  49-undtagelser går til Legal (`art49_gdpr_derogation`). Nye krav: GDPR-ART44-46 og GDPR-TIA. Ny dokumenttype
  `tia` efter EDPB-anbefalinger 01/2020 (seks trin), godkendes af DPO. Fortegnelsen (art. 30(1)(e)) viser
  grundlaget og TIA'en.
- **FR-2 TPA:** Nyt krav DORA-ART28-4 (risikovurdering og due diligence før aftaleindgåelse, art. 28(4)-(5), art.
  29). Det gælder kun, når der indgår en ekstern IKT-leverandør (`dora.third_party`). Ny dokumenttype `tpa` med
  AI-specifikke forhold.
- **FR-3 Fasttrack:** Copilot Studio-agenter får faste svar (adgang fra tredjeland: ja, SCC – forsigtigt) og
  platformdækning af TIA, overførselsgrundlag og TPA for Microsoft-aftalen.
- **FR-4 Verifikation:** De nye krav er `unverified`. EUR-Lex kunne ikke hentes i sessionen.
