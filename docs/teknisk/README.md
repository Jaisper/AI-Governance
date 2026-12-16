# Teknisk dokumentation – AI Governance (AI Control Tower)

Denne dokumentation henvender sig til **IT-sikkerhed**, **udviklingsorganisationen** og kommende
**vedligeholdere**. Brugernes vejledning ligger i [`docs/guide/`](../guide/README.md).

Dokumentationen kan også læses i appen under **Teknisk dokumentation** i menuen, med indholdsfortegnelse og
søgning som brugervejledningen. Det gælder også demoen. Mermaid-diagrammerne vises grafisk her på GitHub og som
kilde i appen.

Dokumentationen beskriver løsningen, som den er på `main` pr. 15.12.2026 efter specs/021 (F8, F4, F3, F1, F7, F5 og F6) og specs/022–026 (regelversion
`2bd061a49784`). Alt, der står her, kan efterprøves i koden, testene, specs og git-historikken.

## Kapitler

| # | Dokument | Indhold |
|---|---|---|
| 01 | [Løsningsbeskrivelse](01-loesningsbeskrivelse.md) | Formål, afgrænsning, komponenter, moduler, API, datamodel, teknologi |
| 02 | [Sikkerhed](02-sikkerhed.md) | Trusselsbillede, adgang, dataflow og -klassifikation, hemmeligheder, revisionsspor, forsyningskæde |
| 03 | [Claude i løsningen](03-claude-i-loesningen.md) | Assistenten og "Spørg vejledningen": hvilke data sendes, værktøjer, kontroller |
| 04 | [Udviklingsforløbet](04-udviklingsforloeb.md) | Hele forløbet 8.–14.12.2026: features, reviews, afhjælpning, tal |
| 05 | [Udviklingsproces og Claude Code](05-udviklingsproces-og-claude-code.md) | Spec-driven proces, constitution, hvordan Claude Code er brugt og styret |
| 06 | [Test og kvalitet](06-test-og-kvalitet.md) | Teststrategi, testsuiter, invarianttests, manuelle tjek, huller |
| 07 | [GitHub og CI/CD](07-github-og-ci-cd.md) | Repo, workflows, Pages, anbefalet opsætning |
| 08 | [Drift](08-drift.md) | Installation, konfiguration, miljøvariabler, backup, opgradering, overvågning |
| 09 | [Vedligehold fremadrettet](09-vedligehold.md) | Roller, kadence, ændringstyper og procedurer |
| 10 | [Kendte begrænsninger og anbefalinger](10-kendte-begraensninger.md) | Samlet liste før produktion, prioriteret |
| 11 | [Formel kodegennemgang](11-kodegennemgang.md) | Værktøjer, gennemgangspakker i risikorækkefølge, invarianter, tjekliste og godkendelseslog |
| 12 | [Styring af kodeændringer](12-styring-af-kodeaendringer.md) | Kort, ikke-teknisk svar på, hvordan AI-skrevne ændringer styres, testes og godkendes – og hvad der mangler |

## Læsevejledning

| Målgruppe | Start med | Derefter |
|---|---|---|
| Kolleger, der vil vide, om AI-ændringer er under kontrol | 12 | 05, 06 |
| IT-sikkerhed | 02, 10 | 03, 08, 07 |
| Udviklingsorganisation / arkitekter | 01, 04, 05 | 06, 07, 09 |
| Udvikler, der gennemgår koden formelt | 11 | 01, 06, 02 |
| Drift | 08 | 02, 09 |
| Vedligeholdere (IT + Compliance) | 09 | 05, 06, [vedligehold af vidensbasen](../vedligehold.md) |
| Ledelse / AI-komité | 04 (overblik), 10 | 03 |

## Øvrig dokumentation
- [Arkitektur (kort)](../arkitektur.md), [Integrationer](../integrationer.md),
  [Vedligehold af vidensbasen](../vedligehold.md), [Sporbarhedsmatrice](../traceability.md)
- [Constitution](../../.specify/memory/constitution.md) – principperne, der går forud for alt andet
- [Specs 001–021](../../specs/) – kravspecifikation, plan og opgaver for hver feature
- [`knowledge/CHANGELOG.md`](../../knowledge/CHANGELOG.md) – vidensbasens regelversioner

> **Status:** Løsningen er et beslutningsstøtteværktøj og en fungerende prototype med demo på GitHub Pages. Den er
> ikke sat i produktion, integrationerne er ikke afprøvet mod rigtige instanser, og vidensbasen er ikke juridisk
> valideret. Hvad der mangler før produktion, står i [kapitel 10](10-kendte-begraensninger.md).
