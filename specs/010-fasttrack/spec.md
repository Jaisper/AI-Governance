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
- **FR-6 Platformsdækning (DPIA, art. 30, DORA-register, AI-oplysning).** Klassifikationen er uændret: en typisk agent udløser art. 30
  (og DPIA, hvis screeningen kræver det – efter indsnævringen af kriteriet sårbare registrerede 12.12.2026 gør den
  det normalt ikke). Men behandlingen er platformens, ikke
  agentens, og dækkes én gang: én DPIA for ensartede behandlinger (GDPR art. 35(1), 2. pkt.) og én
  behandlingsaktivitet i fortegnelsen (art. 30 føres pr. aktivitet). Tilsvarende for DORA-informations-
  registret (føres pr. aftale, art. 28(3)) og oplysning om AI (art. 50(1), platformens agentskabelon). Profilen angiver dækningen
  (`platform_coverage`); referencerne er organisationsspecifikke og ligger i `config/settings.yaml`
  (`fasttrack.<profil>`).
  - Med reference: kravet markeres implementeret, dokumentet vises som "Dækket af platformen", og
    `ropa_reference` sættes til platformens aktivitet.
  - Uden reference: kravet står åbent som "Afventer platformen" – brugeren bliver ikke bedt om at oprette
    dokumentet for agenten.
  - Dækningen gælder kun, mens fasttracket er aktivt. Bortfalder det, åbnes kun de krav, dækningen selv
    markerede (`FastTrack.covered`); status sat af en person røres ikke.
  - Fejlrettelse 12.12.2026: første version bad om DPIA og art. 30-linje for hver agent.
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
