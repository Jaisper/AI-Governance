# Vidensbasens regelversioner

Regelversionen (`knowledge.rule_version()`) er et hash af vidensbasens **normative** indhold: betingelser, ids,
kildetyper, referencer, datoer, kontroller og evidens. Hjælpetekster, titler, beskrivelser, skabeloner og formatering
indgår ikke (se `EDITORIAL_KEYS` i `src/ai_governance/knowledge.py`). En ny version gør gemte vurderinger forældede,
og de genberegnes med `aigov reassess` (specs/012).

Tilføj en linje øverst, hver gang versionen ændres. `tests/test_gdpr_completeness.py` kontrollerer, at den aktuelle
version står her.

| Version | Dato | Ændring |
|---|---|---|
| `15f69c69b119` | 2026-12-16 | specs/027: fasttrack dækker også GDPR-ART28, DORA-ART5-6, -ART9, -ART10, -ART12, -ART17-19, -ART24, PEN-SII-GOV, AIA-ART4 og AIA-GPAI-DEPLOY via platformen eller virksomheden. Kun DORA-ART8 (registrering som IKT-aktiv) er tilbage pr. agent. Klassifikationen er uændret. |
| `2bd061a49784` | 2026-12-15 | specs/025: otte nye dokumenttyper, så alle krav, der ejes af AI Governance, kan opfyldes her – AI-afklaring (art. 3(1)), grundlagsnotat (GDPR art. 5-6, 9, 10, 22(4), FAL § 3 a, AI Act art. 4a), inputdata (art. 26(4) og 26(9)), medarbejderinformation (art. 26(7), HR) samt udbyderens bilag IV-dossier (art. 10, 11, 13, 14), overensstemmelse og registrering (art. 43, 47-49), GPAI-dokumentation (art. 53-55) og misbrugsværn (art. 5(1a)). Fasttrack-agenter dækker behandlingsgrundlaget via platformen. Klassifikationen er uændret (0 af 3012). |
| `682838f10137` | 2026-12-15 | specs/024: ny vejledning `mappings/implementation.yaml` – hvor, hvem, trin og evidens for at implementere hvert krav i det system, der ejer det. Klassifikation og krav er uændrede; versionen skifter kun, fordi filen og dens krav-id'er er nye. |
| `ab06fe01099a` | 2026-12-15 | specs/023: slettefristerne i art. 30-inputtet forudfyldes pr. datakategori (input, output, logs – med AI Act art. 26(6) ved højrisiko – og træningsdata, når modellen trænes internt); `value_mode: all` i dokumenttyperne. Klassifikationen er uændret. |
| `df9110341bdc` | 2026-12-15 | specs/022: spørgsmål, hjælpetekster og svarmuligheder omskrevet til hverdagssprog for forretningen; lovhenvisninger flyttet til reference og »Hvorfor spørger vi?«. Klassifikationen er materielt uændret (0 af 3012 på samme input). |
| `b5a5460ccc33` | 2026-12-15 | Spørgsmålene `business_service` og `aris_processes` omformuleret, så forskellen er tydelig: forretningsservicen er det overordnede niveau i CMDB'en, ARIS-processerne er de konkrete procestrin, hvor systemets output bruges. Ingen ændring i regler eller klassifikation (golden master 0 af 3012). |
| `f6760a3699b4` | 2026-12-15 | specs/021 F5/F6: `decisive_answers` i dpia.yaml udvidet med special_data_types, data_subjects, processing_duration, decision_role, output_determining og evaluation_systematic; ny `not_decisive` med begrundelse for use_cases og techniques. DPIA-screening, -dokument og risikoforslag bruger de samme justerede svar som klassifikationen. |
| `c4d24ab1eaff` | 2026-12-15 | specs/021 F1: `assumptions` i dpia.yaml. Et hårdt DPIA-grundlag, der kun er opfyldt på grund af ubesvarede spørgsmål, markeres som antaget; hviler hele grundlaget på antagelser, er DPIA'en påkrævet, indtil spørgsmålene er besvaret. |
| `d59f0e7cbf71` | 2026-12-15 | specs/021 F3: oplysninger om strafbare forhold (art. 10) adskilles fra art. 9 (`gdpr.art9_data`, `gdpr.criminal_data`). Datatilsynets liste pkt. 7, GDPR-ART22-4, PEN-HEALTH-DATA, art. 9-grundlaget og risikoen for brud på følsomme oplysninger gælder kun art. 9. Nyt spørgsmål `art10_basis` og krav GDPR-ART10 (databeskyttelsesloven § 8). |
| `d006b9d5d4f8` | 2026-12-15 | specs/021 F4: profilering efter GDPR art. 4(4) ud fra anvendelsen (`gdpr_profiling`): tegning, svindel og hvidvask er altid profilering; markedsføring, skade og HR antages profilering, når svaret mangler. Hvidvaskovervågning, der angives ikke at påvirke personer, er en modstrid. |
| `58501d3f8092` | 2026-12-14 | specs/016: tredjelandsspørgsmålet stilles efter DORA's leverandørbegreb; art. 30-linjen viser uafklaret overførsel; TIA og TPA har en struktureret konklusion; TIA revurderes mindst årligt; TPA angiver aftalens status. |
| `5fa795cffff2` | 2026-12-14 | specs/015: spørgsmål om adgang fra tredjelande og overførselsgrundlag; krav GDPR-ART44-46, GDPR-TIA og DORA-ART28-4 (ikke kontrolleret); dokumenttyperne TIA og TPA, kun når de er relevante; fasttrack dækker dem via Microsoft-aftalen. |
| `092d68bb8fc7` | 2026-12-13 | specs/014: verifikation angives pr. krav (de fem krav fra specs/013 er ikke kontrolleret); fasttrack dækker GDPR-ART13-14, -ART25, -ART32 og -ART33-34 via platformen; spørgsmåls- og stopspørgsmålstekster og skabelonernes struktur er normative; art. 49(2)-registrering er en opfølgning, ikke et juridisk spørgsmål. |
| `1366db5e1d07` | 2026-12-13 | specs/013: regelversionen beregnes kun af normativt indhold. Nyt spørgsmål om børn under 18 (WP248 kriterium 7, AI Act art. 9(9)); krav GDPR-ART13-14, -ART25, -ART32, -ART33-34 og AIA-ART9-9; GDPR-brud som parallelt hændelsesspor; art. 49(2)-registrering kan afvente. |
