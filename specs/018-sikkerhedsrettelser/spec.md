# 018 – Sikkerhedsrettelser før kodegennemgang

**Status**: Implementeret · **Dato**: 2026-12-14

## Baggrund
Den tekniske dokumentation (specs/017, `docs/teknisk/02-sikkerhed.md` §11 og kapitel 10) beskriver kendte
sikkerhedsfund i koden. De rettes, før koden omstruktureres og gennemgås formelt af en udvikler (specs/019), så
gennemgangen sker på den rettede kode. Rollebaseret adgangsstyring (S2) kræver SSO-grupper og er ikke en del af
denne spec.

## Krav
- **FR-1 (S3) Assistentsessioner pr. bruger.**
  - En samtale med assistenten tilhører systemet **og** brugeren (`X-Remote-User`). En anden bruger på samme
    system får sin egen samtale.
  - Værktøjskald logges med den bruger, der har samtalen.
  - Sessioner udløber efter 30 minutters inaktivitet. Der holdes højst 200 samtidige sessioner, og den ældste
    fjernes først.
- **FR-2 (S8) Kun mennesker bekræfter svar.**
  - Assistenten har ikke længere værktøjet `confirm_answers`. Ubekræftede svar (forudfyldt eller udledt)
    bekræftes af brugeren med **Bekræft** i formularen. I `aigov agent` sker det ved et fast
    ja/nej-spørgsmål, som programmet stiller, ikke modellen.
  - Svar, brugeren selv har givet i samtalen, gemmes med kilden `agent` ("Assistent – brugerens svar"), så
    revisionssporet skelner dem fra svar indtastet i formularen.
- **FR-3 (S5) Beskyttelse mod forespørgsler fra fremmede sider (CSRF).**
  - Ændrende kald (POST, PATCH, PUT, DELETE) til `/api/` kræver headeren `X-Requested-With: aigov`. En anden
    hjemmeside kan ikke sætte den uden CORS-tilladelse, og appen giver ingen.
  - Sender browseren en `Origin`-header, skal den svare til appens egen vært.
  - Afvisning giver 403.
- **FR-4 (S5) Sikkerhedsheadere.** Alle svar har:
  - `Content-Security-Policy` (kun egne scripts, ingen indlejring i rammer)
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: no-referrer`
- **FR-5 (S6) OpenAPI-dokumentation er lukket som standard.** `/api/docs` og `/openapi.json` er kun
  tilgængelige med `AIGOV_API_DOCS=1`.
- **FR-6 (S1) Krav om SSO-bruger.** Med `AIGOV_REQUIRE_REMOTE_USER=1` afvises API-kald uden `X-Remote-User`
  (401) i stedet for at bruge aktøren "web". Det anbefales i produktion.
- **FR-7 (S4) Forankring af revisionssporet.**
  - `aigov audit --head` udskriver seneste hændelses nummer og hash, så det kan gemmes uden for databasen.
  - `aigov audit --verify --anchor SEQ:HASH` kontrollerer desuden, at hændelse `SEQ` stadig har den hash. Det
    opdager en omskrevet kæde.
  - API: `GET /api/audit/verify?anchor=SEQ:HASH`.

## Succeskriterier
- Testene dækker hvert krav, `pytest` er grøn, og regelversionen er uændret.
- Webfladen virker i browseren uden konsolfejl og uden CSP-overtrædelser. Det gælder også Pages-demoen, der ikke
  bruger HTTP.
