# 012 – Livscyklus: godkendelser og vurderinger, der forældes (fase 3)

Baggrund: review efter fase 2 (13.12.2026, rapporten ligger uden for repoet) med fund R3-01 – R3-10. Denne feature
retter de to høje fund og de tre nærmeste: R3-01 – R3-05. Primærkilde læst 13.12.2026: AI Act, konsolideret tekst
02024R1689-20260727 (art. 3(11), 3(57), 27, 111, 113).

## Principper
Som specs/011. Desuden: **en godkendelse er kun gyldig for det grundlag, den blev givet på**, og **en vurdering er kun
aktuel, hvis en genberegning i dag med den gældende vidensbase giver det samme resultat**.

## Funktionelle krav

### FR-1 Godkendelser bindes til deres grundlag (R3-01)
- Når en DPIA eller et udløst dokument godkendes, gemmes et fingeraftryk af grundlaget (`approved_basis`):
  - DPIA: screeningens grundlag (`gdpr.dpia_basis`) og svarene på skabelonens forudfyldte spørgsmål.
  - Dokument: om dokumentet stadig udløses, og værdierne af de svar og fakta, dokumenttypen bygger på
    (pladsholdere `{a:..}`/`{f:..}`, `prefill`, betingelser i `trigger`/`when`; `req.*` som tilstedeværelse).
- Ved hver genberegning sammenlignes grundlaget. Er det ændret, markeres godkendelsen `needs_review`
  (status forbliver "Godkendt" som bevis for, hvad der blev godkendt), og:
  - der oprettes et `legal_review`-punkt (`approval_stale.<type>`), så vurderingens status ikke er `complete`
  - de krav, godkendelsen opfylder (DPIA: GDPR-ART35; dokumenter: `satisfies`), markeres "skal genbekræftes"
  - målsystemerne modtager status `needs_review` i stedet for `approved`
  - revisionssporet får hændelsen `approval.needs_review`, første gang det sker
- Markeringen fjernes kun ved at genåbne, gennemgå og godkende dokumentet igen (nyt grundlag gemmes).
- Hjemmel: GDPR art. 35(11); AI Act art. 27(2), 2. pkt.

### FR-2 Forældede vurderinger opdages og genberegnes (R3-02)
- En vurdering er **forældet**, hvis en genberegning med vurderingsdato i dag og den gældende vidensbase giver
  et andet resultat end det gemte (fakta, status, åbne punkter, krav og deres anvendelighed, godkendelsers
  `needs_review`). Ren ændring af vurderingsdatoen tæller ikke.
- Årsager vises: regelversionen er ændret; krav er gået fra "gælder fra" til "gælder nu"; resultatet er ændret.
- Synkronisering blokeres, mens vurderingen er forældet.
- `reassess` (service, API `POST /api/reassess`, CLI `reassess`) genberegner alle ikke-arkiverede systemer, der er
  forældede, og logger `classification.reassessed` med gammel og ny regelversion og vurderingsdato og årsagerne.
  Kører automatisk ved opstart af webappen og demoen.
- `rule_version` caches pr. proces (vidensbasen ændres ikke under kørsel).

### FR-3 Art. 111(2) kræver ibrugtagning og Legals bekræftelse (R3-03)
- Overgangsreglen kan kun gøres gældende, når: datoen er gyldig og ikke efter vurderingsdatoen, designet ikke
  ændres væsentligt, og systemet er i produktion – eller er en pilot, der bruges på rigtige sager til sit formål
  (nyt spørgsmål `pilot_real_use`). Test under virkelige forhold er ikke ibrugtagning (art. 3(57)).
- En dato efter vurderingsdatoen giver et åbent punkt ("planlagt ibrugtagning"); reglen vurderes igen, når
  datoen er passeret (FR-2).
- Er betingelserne opfyldt, er overgangsreglen `claimed`. Den anvendes først, når Legal har registreret en
  beslutning (`art111_2`: `confirmed`/`rejected`), bundet til grundlaget som art. 6(3)-beslutningen. Indtil da
  vises højrisikokravene som kommende/gældende krav – ikke som fritaget.

### FR-4 DPO'en kan ikke godkende sin egen DPIA – heller ikke uden navn (R3-04)
- DPO'ens navn er påkrævet, før DPIA'en sendes til DPO-vurdering eller godkendes.
- Navne sammenlignes uden forskel på store/små bogstaver og mellemrum.
- Den dataansvarliges DPIA-beslutning registrerer DPO'ens navn, og DPO'en kan ikke selv registrere beslutningen.

### FR-5 Konsistenstjek mellem anvendelse og svar (R3-05)
Nye tjek i `knowledge/rules/classification.yaml` (modstrid → konservativ antagelse og status `inconsistent`):
- kundechat, men "interagerer ikke med personer"
- tegning eller skadesbehandling, men "ingen personoplysninger"
- tegning eller skadesbehandling, men "ingen følsomme oplysninger"
- tegning eller skadesbehandling, men "ingen retsvirkning eller tilsvarende betydelig virkning"

## Ikke omfattet (senere)
R3-06 (børn), R3-07 (GDPR art. 33/34, 25, 32), R3-08 (regelversion kun for normative filer), R3-09 (EU-database),
R3-10 (skærpet begrundelse), F-10 (rollestyring), F-12 (agentens bekræftelser), F-20 (forankring).
