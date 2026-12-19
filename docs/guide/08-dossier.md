# Dossier og revisionsspor

Dossieret samler alt om systemet: svar med kilde, klassifikation med begrundelser, krav og status, DPIA,
dokumenter, synkronisering og revisionsspor. Øverst står vurderingens status, vurderingsdato og regelversion,
så det kan ses, hvilke regler vurderingen bygger på. Beslutninger (art. 6(3) og DPIA) vises med beslutningstager,
dato og begrundelse, og hvert krav viser kildetype, anvendelsesdato og om det skal genbekræftes.

Dossieret er dokumentation for selskabets egen vurdering – ikke en juridisk godkendelse.

## Hent dossieret
**⬇ Download dossier (Markdown)** eller **Udskriv** giver et samlet dokument til revision, AI-komité eller tilsyn.

Dossieret indeholder også afsnittet **Ved en hændelse** med pligter og frister pr. spor (AI Act, DORA, GDPR).

## Revisionsspor
Alle ændringer – svar, bekræftelser, kravstatus, dokumenter, synkroniseringer, arkivering – skrives til et
**append-only, hash-kædet** revisionsspor med aktør, tidspunkt og før/efter-værdi. Beslutninger logges som
*decision.recorded* med det grundlag, de bygger på. Genberegninger logges som *classification.reassessed*
(årsag samt gammel og ny regelversion), bortfaldne godkendelser som *approval.needs_review*, og nye faste svar
fra en udvidet fasttrack-profil som *fasttrack.migrated*. Sporet holder også, når flere brugere eller processer
skriver samtidig: gemmer to samme system på én gang, afvises den sidste, som skal genindlæse og prøve igen. Sporet kan ikke
ændres eller slettes. **Verificér revisionsspor** kontrollerer, at kæden er intakt.

**Udtræk logges også.** Når nogen downloader et dossier, en DPIA, et dokument eller en CSV-eksport – i webfladen eller
via kommandolinjen – skrives det som *data.exported* med bruger, tidspunkt og hvad der blev hentet. Almindelig
visning af skærmbilleder logges ikke; den fremgår af adgangsloggen hos SSO-proxyen.

## Periodisk gennemgang
Governance-niveauet bestemmer, hvor ofte systemet skal gennemgås (12, 24 eller 36 måneder). Dokumenter har også
en gennemgangsdato.
