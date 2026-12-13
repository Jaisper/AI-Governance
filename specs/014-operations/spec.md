# 014 – Drift: samtidige skrivninger, eksplicit verifikation, nye spørgsmål, DPO-identitet og hændelser

Grundlag: review efter fase 4 (fund R4-01 – R4-09). Rapporten ligger uden for repoet.

## Krav
- **FR-1 Nye påkrævede spørgsmål (R4-01):** Kommer der et nyt påkrævet spørgsmål til, bortfalder trufne beslutninger
  og godkendelser ikke, hvis de stadig kan holde. Kan mindst ét muligt svar på de ubesvarede spørgsmål (højst 32
  kombinationer) genskabe grundlaget, gælder beslutningen eller godkendelsen *foreløbigt* med et åbent punkt.
  Fasttrack-systemer får de nye faste svar fra profilen (`fasttrack.migrated` i audit-loggen).
- **FR-2 Eksplicit verifikation (R4-02):** Hvert krav angiver selv `verification` (og ved `verified_primary` også
  `verified_on` og `verification_note`). `defaults` må ikke indeholde verifikationsfelter – loaderen afviser det.
  De fem krav fra specs/013 står som `unverified`, indtil de er kontrolleret mod primærkilden.
- **FR-3 Samtidige skrivninger (R4-03):** Hver skrivning sker i én `BEGIN IMMEDIATE`-transaktion, så audit-kæden
  ikke forgrener sig ved flere processer. `save()` afviser en forældet version med `ConflictError`.
- **FR-4 DPO-identitet (R4-04):** DPO'er konfigureres i `roles.dpo` (login → navn). Er der konfigureret DPO'er, skal
  den rådgivende DPO vælges blandt dem; login og navn gemmes (`dpo_user`, `dpo_name`). En konfigureret DPO kan ikke
  træffe eller godkende den dataansvarliges beslutning – uanset om der matches på login eller navn.
- **FR-5 Fasttrack og GDPR (R4-05):** Fasttrack-profilen dækker GDPR-ART13-14, -ART25, -ART32 og -ART33-34 via
  platformens dokumentation (oplysningstekst, privacy by design, sikkerhed, brudproces).
- **FR-6 Hændelser (R4-06):** Vurderingen, API'et (`GET /api/systems/{id}/incident-duties`) og dossieret viser,
  hvad der skal ske ved en hændelse: spor (AI Act, DORA, GDPR), pligter, frister og betingelser.
- **FR-7 Regelversion (R4-07):** Et spørgsmåls og et stopspørgsmåls `text` er normativ. Skabelonernes struktur
  (`prefill`, værdier, required) er normativ, og svar/fakta (`{a:…}`/`{f:…}`), som redaktionel tekst henter ind,
  tæller med.
- **FR-8 Fritekst (R4-08):** Begrundelser, DPO-rådgivning og begrundelser pr. kriterium skal være på mindst 20 tegn
  og må ikke være pladsholdere (fx "x", "TODO", "OK"). En reference må ikke være en pladsholder og skal indeholde et
  nummer. API'et afviser tekstfelter over 10.000 tegn og objekter/lister med over 500 elementer (HTTP 413).
- **FR-9 Årsager og opfølgning (R4-09):** En forældet vurdering nævner konkret, hvilken dato i svarene der er
  passeret, og om status ændres. Manglende art. 49(2)-registrering er en sporet opfølgning (åbent punkt), som ikke
  holder status i "afventer Legal".
