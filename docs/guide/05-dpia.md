# DPIA – konsekvensanalyse

En konsekvensanalyse vedrørende databeskyttelse (DPIA, GDPR art. 35) er påkrævet, når behandlingen
sandsynligvis indebærer en høj risiko for de registreredes rettigheder.

## Screeningen
Løsningen screener automatisk efter Datatilsynets/EDPB's kriterier, bl.a.:
- evaluering eller scoring, automatiske afgørelser med retsvirkning (art. 22)
- følsomme oplysninger (fx helbred), behandling i stort omfang, sammenkøring af datasæt
- sårbare registrerede (fx syge og personer med nedsat erhvervsevne – og medarbejdere, når behandlingen handler
  om dem som medarbejdere, fx rekruttering eller overvågning; ikke når de blot bruger et værktøj), systematisk
  overvågning
- **ny teknologi** – AI-systemer, der påvirker enkeltpersoner (en model, der kun arbejder på aggregerede data,
  udløser ikke dette kriterie alene)

Opfyldes **to eller flere** kriterier – eller et af de kriterier, der altid udløser en DPIA, fx højrisiko-AI
med personoplysninger – er en DPIA påkrævet. Screeningen viser, hvilke kriterier der er opfyldt og hvorfor.

## Udarbejd DPIA'en
Klik **Opret DPIA** på vurderingen. Skabelonen følger art. 35(7): beskrivelse af behandlingen, nødvendighed og
proportionalitet, risikovurdering (forslag til risici ud fra svarene), foranstaltninger, DPO'ens rådgivning og
de registreredes synspunkter. Felter, der kan udledes af registreringen, er forudfyldt.

## Status og godkendelse
**Udkast → Til DPO-vurdering → Godkendt**. DPO'ens navn og rådgivning skal registreres før godkendelse. Er restrisikoen
fortsat høj, vises et rødt banner: Datatilsynet skal høres, før behandlingen påbegyndes (art. 36), og høringens
reference/j.nr. registreres. DPIA'en kan hentes som markdown.

## Sammenhæng med FRIA
For højrisiko-AI skal der også laves en FRIA (AI Act art. 27). FRIA'en kan henvise til DPIA'en, så samme
analyse ikke laves to gange (art. 27(4)). Se [Dokumenter](06-dokumenter.md).
