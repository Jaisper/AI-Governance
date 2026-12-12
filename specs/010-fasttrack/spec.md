# 010 – Fasttrack for agenter bygget af medarbejdere (Copilot Studio)

## Problem
Medarbejdere kan selv bygge agenter i Microsoft Copilot Studio. Der bliver mange, og de fleste er
lavrisiko (fx spørgsmål/svar ud fra et SharePoint-site). Det fulde forløb (10-20 min.) opleves som
bureaukrati, og agenter bygges uden om inventaret – det er en større risiko end en kort registrering.

## Princip
Fasttracket **forkorter registreringen – det springer ikke vurderingen over**. Svarene skrives som
almindelige svar og klassificeres af samme regler som alle andre systemer (constitution I).

## Krav
- **FR-1 Profiler som data.** Fasttrack-profiler ligger i `knowledge/intake/fasttrack.yaml`: de spørgsmål,
  der stilles (`ask`), stopspørgsmål (`checks`), platformens faste svar (`platform_answers`), svar der følger
  af "nej" til alle stopspørgsmål (`pass_answers`) og gentjek-interval (`recheck_months`).
  Første profil: `copilot_studio`.
- **FR-2 Stopspørgsmål.** Hvert stopspørgsmål besvares ja / nej / ved ikke. Kun "nej" til alle giver
  fasttrack. "Ja" eller "ved ikke" til ét af dem henviser systemet til det normale forløb med begrundelse
  og hjemmel pr. stopspørgsmål (constitution III). Alle stopspørgsmål skal besvares.
- **FR-3 Samme klassifikation.** Ved fasttrack skrives `platform_answers` + `pass_answers` som svar med
  kilde `fasttrack` og klassificeres normalt. Ved henvisning skrives kun `platform_answers`; resten
  besvares i det normale forløb. Fasttracket kan aldrig give en mildere klasse end det normale forløb
  med de samme svar.
- **FR-4 Bortfald.** Ændres et svar, som fasttracket har sat (`pass_answers`), bortfalder fasttracket:
  systemet vises som "Fasttrack bortfaldet" og behandles som et normalt system.
- **FR-5 Gentjek.** Ved fasttrack sættes en gentjek-dato (`recheck_months`). Ejeren kan gentjekke ved at
  besvare stopspørgsmålene igen; gentjek efter fristen vises som overskredet.
- **FR-6 Fælles DPIA (valgfri).** GDPR art. 35(1), 2. pkt. tillader én konsekvensanalyse for ensartede
  behandlinger. Angiver Compliance `shared_dpia.reference` i profilen, markeres GDPR-ART35 som
  implementeret med henvisning til den fælles DPIA, når et system får fasttrack. Uden reference gælder
  DPIA-kravet som normalt.
- **FR-7 Revisionsspor.** Fasttrack, henvisning og gentjek skrives til revisionssporet med alle svar på
  stopspørgsmålene.
- **FR-8 UI.** "+ Registrér AI-system" giver valget mellem fuld registrering og fasttrack. Fasttrack-siden
  viser platformens faste svar, så brugeren kan se, hvad der antages. Systemets sider viser fasttrack-
  status, gentjek-dato og evt. henvisningsgrunde. Inventaret markerer fasttrack-systemer.

## Åbent juridisk punkt
Bygger en medarbejder en agent oven på en GPAI-model og tager den i brug internt, kan virksomheden være
**udbyder** af agenten efter AI Act art. 3(3). For lavrisiko-agenter har det især betydning for art. 50.
Profilen svarer `markets_under_own_name: false` og `modifies_purchased_system: false` – rollen skal
valideres af Compliance/jura, før fasttracket tages i brug.
