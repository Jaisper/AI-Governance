# 024 – Kravimplementering på tværs af systemer

**Status:** Implementeret · **Dato:** 15.12.2026

## Baggrund
Hvert krav har et system, der ejer opfølgningen (Decision Focus, ServiceNow, ARIS eller AI Governance selv), men
løsningen sagde ikke, hvordan kravet implementeres dér, hvem der gør det, eller hvor evidensen ligger. Status kunne
sættes til Implementeret eller Ikke relevant uden henvisning eller begrundelse, og der var intet overblik over åbne
opgaver pr. system.

## Beslutning om master for status
**Model (a):** Kravstatus vedligeholdes i AI Governance og sendes til Decision Focus ved synkronisering, som i dag.
Model (c) – 1. linje melder status her, 2. linje bekræfter i Decision Focus – er udskudt.

## Krav
- **FR-1** Hvert krav viser »Sådan implementeres kravet«: hvor (system og sted), hvem, trin og den henvisning, der
  forventes som evidens. Teksten kommer fra `knowledge/mappings/implementation.yaml`: en standard pr. system, som kan
  erstattes for det enkelte krav. Dokumenter og beslutninger her, der opfylder kravet automatisk ved godkendelse,
  nævnes.
- **FR-2** Status **Implementeret** kræver en henvisning til evidensen (fx kontrol-id i Decision Focus, sagsnummer i
  ServiceNow, model-id i ARIS eller dokument-id her). Automatisk Implementeret (godkendt dokument, DPIA eller
  DPIA-beslutning) sætter henvisningen selv.
- **FR-3** Status **Ikke relevant** kræver en begrundelse.
- **FR-4** Henvisning og begrundelse gemmes på kravet, skrives i revisionssporet, bevares ved genberegning og sendes
  til Decision Focus (`evidence_ref`, `status_note`). Sættes kravet tilbage til Åben, fjernes henvisningen; I gang
  beholder den.
- **FR-5** Overblik pr. system: antal åbne og igangværende krav, der gælder nu, og hvem der typisk løser dem. Et klik
  filtrerer kravlisten.
- **FR-6** CSV-eksport af kravene på tværs af inventaret (`/api/obligations/export.csv`, `?aabne=1` for kun åbne og
  igangværende). Arkiverede systemer er udeladt.
- **FR-7** Brugervejledningen får afsnittet »Sådan implementeres krav«.

## Afgrænsning
Ingen tilbagelæsning af status fra Decision Focus, ServiceNow eller ARIS. Ingen ændring i klassifikation eller krav.
