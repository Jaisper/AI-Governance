# 013 – Børn, GDPR-brud og -krav, normativ regelversion, art. 49(2) og fravalg af formodet DPIA

Grundlag: review efter fase 2 (fund R3-06 – R3-10). Rapporten ligger uden for repoet.

## Krav
- **FR-1 Børn (R3-06):** Nyt spørgsmål `minors_affected` (ja/nej/ved ikke), stilles ved personoplysninger eller
  påvirkning af personer. Faktum `subjects.minors` – "ved ikke" og manglende svar antages som ja med åbent punkt.
  Børn tæller som sårbare registrerede (WP248 kriterium 7), giver risikoen `minors` i DPIA-kataloget og kravet
  AIA-ART9-9 for udbydere af højrisiko-AI (AI Act art. 9(9)).
- **FR-2 GDPR-krav og brud (R3-07):** Nye krav GDPR-ART13-14, GDPR-ART25, GDPR-ART32 og GDPR-ART33-34 (bindende
  EU-ret). `incidents.yaml` får sporet `gdpr_breach` (art. 33-34, 72 timer), som gælder parallelt med AI Act og
  DORA, når systemet behandler personoplysninger. ServiceNow får `u_ai_gdpr_breach_track`.
- **FR-3 Regelversion (R3-08):** `rule_version` beregnes af vidensbasens normative indhold – ikke hjælpetekster,
  titler, beskrivelser, skabeloner, svarmulighedernes tekster eller formatering. `knowledge/CHANGELOG.md` kobler
  hver version til ændringerne; en test kræver, at den aktuelle version står der.
- **FR-4 Art. 49(2) (R3-09):** Godkendelse af art. 6(3)-undtagelsen kræver ikke registreringen i EU-databasen.
  Mangler den for en udbyder, står et åbent punkt til Legal (`art49_registration_pending`), indtil referencen er
  registreret på beslutningen (usikkerhed U-1).
- **FR-5 Fravalg af formodet DPIA (R3-10):** Ved `presumed_required` kræver udfaldet `no_high_risk` en begrundelse
  for hvert opfyldt WP248-kriterium (`criteria_rationale`). Begrundelserne gemmes på beslutningen, logges og vises i
  DPIA-dokumentet og dossieret. Vurderingen oplyser, at beslutningen fraviger formodningen.
