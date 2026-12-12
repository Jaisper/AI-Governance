# Integration til målsystemer

Løsningen er **system of record** for hele dossieret. Målsystemerne får kun de felter, der er aftalt i
dataejerskabs-mappingen – resten bliver i governance-store.

## Hvad sendes hvorhen
| System | Får |
|---|---|
| **ServiceNow** (CMDB) | AI-CI med risikoklasse, DORA-kritikalitet og relation til forretningsservice |
| **Decision Focus** (GRC) | Aktiv + én kravvurdering pr. gældende krav, DPIA- og dokumentstatus |
| **ARIS** (processer) | Anvendelsessystemtype, proceslinks og kontrolpunkter, der skal modelleres |

Integrationsskærmen viser for hvert system præcis hvilke felter og værdier der sendes, og hvad der **bliver kun her**.

## Synkronisering
1. Gennemse forhåndsvisningen (dry-run – intet sendes).
2. Klik **Synkronisér til …** for det enkelte system og bekræft. Handlingen registreres i revisionssporet.
3. Status vises som **Ajour**, **Ændret siden sidste sync** eller **Ikke synkroniseret** – også på inventaret.

Synkronisering kræver en **færdig og bekræftet registrering**: mangler et påkrævet svar, eller er et hentet
svar ikke bekræftet, afvises synkroniseringen, så et ufærdigt billede ikke når målsystemerne.

## I demoen
Integrationerne er simulerede: intet sendes, men du ser, hvad der ville blive sendt.
