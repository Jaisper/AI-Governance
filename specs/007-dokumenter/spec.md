# Feature 007: Dokumentmotor – udløste compliance-dokumenter

## Baggrund
DPIA'en (006) viste mønstret: klassifikationen afgør, *om* et dokument kræves, og registreringen kan
forudfylde det meste af indholdet. Samme mønster gælder for en række andre dokumenter. I stedet for at
kode hvert dokument for sig defineres de i YAML (`knowledge/artefacts/*.yaml`), så Compliance kan
vedligeholde udløsere, afsnit, forudfyldning og godkendelse uden kodeændringer.

## Omfang
| Type | Udløses af | Format | Opfylder |
|---|---|---|---|
| `fria` – FRIA (AI Act art. 27) | krav AIA-ART27 | dokument; genbruger DPIA (art. 27(4)) | AIA-ART27 |
| `ropa` – input til art. 30-fortegnelsen | krav GDPR-ART30 | **registerlinje** til jeres Excel-fortegnelse (CSV / kopiér som tabel) | GDPR-ART30 |
| `dora_roi` – linje i DORA-informationsregistret | krav DORA-ART28 | registerlinje (udvalgte felter fra ITS 2024/2956) | DORA-ART28 (sammen med exit) |
| `dora_exit` – exitstrategi (DORA art. 28(8)) | DORA-ART28 + kritisk/vigtig funktion | dokument | DORA-ART28 |
| `customer_texts` – kundetekster (AI Act art. 50/86, GDPR art. 13-14/22) | gennemsigtighed, personoplysninger, art. 22 | dokument; afsnit vises efter betingelse | – (tekster er input til release) |
| `sii_outsourcing` – outsourcingvurdering og underretning | krav PEN-SII-OUTS | dokument | PEN-SII-OUTS |
| `art6_4` – undtagelse fra højrisiko | krav AIA-ART6-4 | dokument | AIA-ART6-4 |

Ikke omfattet: teknisk dokumentation (bilag IV) – håndteres separat. Art. 30-fortegnelsen føres fortsat
i Excel; systemet leverer kun input (én linje pr. AI-system og samlet eksport for hele inventaret).
DPIA'en beholder sin egen implementering (risikomatrix, art. 36) men vises i samme dokumentoversigt.

## Krav
- FR-1 Dokumenttyper defineres i YAML: udløser (betingelse), afsnit (`text` eller `line`), forudfyldning,
  godkendelsesforløb, krav der opfyldes og evt. registerformat.
- FR-2 Oversigten for et system viser alle udløste dokumenter (inkl. DPIA) med status og hvorfor de udløses;
  dokumenter, der ikke længere udløses, markeres.
- FR-3 Opret forudfylder afsnit ud fra svar, fakta, organisation og DPIA'en. Forslag beregnes løbende, så
  et afsnit kan opdateres, hvis DPIA eller svar ændres ("Brug forslag").
- FR-4 Forløb: udkast → til gennemgang (navngiven rolle) → godkendt, eller udkast → godkendt for
  registerlinjer. Påkrævede afsnit valideres før gennemgang; afsnit markeret `approve` (fx anmeldelse til
  myndighed) først ved godkendelse. Godkendte dokumenter er låst indtil genåbning.
- FR-5 Ved godkendelse sættes de krav, dokumentet opfylder, til implementeret – når alle udløste dokumenter
  for kravet er godkendt. Revurderingsdato sættes ud fra styringsniveauet.
- FR-6 Eksport: Markdown for dokumenter; CSV (semikolon, UTF-8 med BOM – åbner korrekt i dansk Excel) og
  tabulatorsepareret kopi til indsætning i Excel for registerlinjer. Samlet CSV for hele inventaret.
- FR-7 Alle ændringer i revisionssporet (`artefact.created/updated/status`); arkiverede systemer er skrivebeskyttede.
- FR-8 Status sendes til Decision Focus (`fria_status`, `exit_strategy_status`, `outsourcing_status`, `art6_4_status`).
