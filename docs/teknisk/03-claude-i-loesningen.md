# 03 – Claude i løsningen

Kapitlet handler om Claude **som komponent i produktet**. Hvordan Claude Code er brugt til at **udvikle**
løsningen, står i [kapitel 05](05-udviklingsproces-og-claude-code.md).

## 1. Princip
> "LLM-agenten indsamler, forklarer og foreslår – den træffer aldrig den regulatoriske afgørelse."
> (constitution, princip I)

Klassifikation, kravafledning, DPIA-screening og dokumentudløsning er ren, deterministisk Python over YAML. Claude
indgår to steder. Begge er **valgfrie**, og løsningen virker fuldt ud uden:

| Funktion | Modul | Fallback uden Claude |
|---|---|---|
| **✦ Assistent** (samtale-intake) i webfladen og `aigov agent` | `intake/agent.py`, `intake/tools.py` | Formularen og `aigov intake` (regelbaseret) |
| **Spørg vejledningen** | `guide.py` (`GuideAssistant`) | Søgningen i vejledningen (altid til rådighed) |

I GitHub Pages-demoen er begge slået fra.

## 2. Teknisk opsætning
| Parameter | Assistent | Spørg vejledningen |
|---|---|---|
| API | Messages API (`client.beta.messages.create`) | Samme |
| Model | `agent.model` i settings, standard `claude-opus-5-5` | `guide.model`, ellers agentens model |
| Thinking | Adaptive | Adaptive |
| Effort | `agent.effort`, standard `medium` | `guide.effort`, standard `low` |
| `max_tokens` | 16.000 | 4.000 |
| Output | Tekst + værktøjskald | Struktureret JSON (`json_schema`: svar, kilder, `in_guide`) |
| Prompt caching | – | Vejledningen sendes som stabilt systempræfiks med `cache_control` |
| Fallback | Server-side fallback (`server-side-fallback-2026-07-01`, `fallbacks="default"`) | Samme |
| Legitimation | `ant auth login` eller `ANTHROPIC_API_KEY` | Samme |

Fejl håndteres eksplicit:
- Ved overbelastning, API-fejl og forbindelsesfejl får brugeren en dansk besked og bliver henvist til formularen.
- Samtalen rulles tilbage. Allerede registrerede svar bevares.
- Et `refusal`-svar giver en neutral besked.

## 3. Assistenten (agent)
**Manuel tool-loop** (ikke SDK'ens automatiske runner): hvert værktøjskald udføres af løsningen selv og logges i
revisionssporet som `agent.tool.<navn>` med argumenterne.

| Værktøj | Gør | Kan ikke |
|---|---|---|
| `get_open_questions` | Henter de næste relevante spørgsmål med hjælpetekst, "hvorfor" og hjemmel | – |
| `record_answers` | Registrerer svar. Brugerens egne svar gemmes med kilden `agent`. Svar, som modellen selv udleder (`user_stated=false`), gemmes som `agent_inferred` og **ubekræftede** | Bekræfte svar. Et svar, der allerede er ubekræftet, forbliver ubekræftet (specs/018) |
| `lookup_external` | Søger kandidater i ServiceNow/ARIS/Decision Focus | Skrive til målsystemer |
| `prefill_from_external` | Henter felter fra et kildesystem som **ubekræftede** svar | – |
| `get_classification` | Læser den deterministiske klassifikation og begrundelserne | Ændre den |

Assistenten har **ingen** værktøjer til at:
- bekræfte svar (værktøjet `confirm_answers` er fjernet i specs/018)
- træffe eller ændre beslutninger (art. 6(3), DPIA, art. 111(2), art. 49)
- godkende DPIA eller dokumenter
- ændre kravstatus
- synkronisere til målsystemer
- arkivere

Systemprompten (`SYSTEM_PROMPT` i `agent.py`) er på dansk. Den instruerer i at:
- spørge kort
- bruge spørgsmålenes egne begrundelser og ikke opfinde andre
- aldrig ændre svar for at opnå et andet resultat
- henvise til Compliance ved uenighed

## 4. Hvilke data sendes til Anthropic
| Funktion | Sendes | Sendes ikke |
|---|---|---|
| Assistent | Systemprompt, værktøjsdefinitioner, brugerens beskeder, spørgsmål med hjælpetekster, svarene på det aktuelle system, opslagsresultater fra ServiceNow/ARIS, klassifikationsresumé | Andre systemer i inventaret, revisionssporet, hemmeligheder |
| Spørg vejledningen | Brugerens spørgsmål (højst 500 tegn) og vejledningens tekst | **Ingen** systemdata |

Dataklassifikation: Registreringer er interne/fortrolige forretningsdata (kap. 02 §2). Før produktion skal
følgende være på plads:
- en databehandleraftale med Anthropic
- en afklaring af datalokation og opbevaring, herunder om tredjelandsoverførsel kræver TIA. Løsningen udløser
  selv en TIA-vurdering for sådanne systemer.
- en registrering af **løsningen selv** i AI-inventaret.

Assistenten er et chat-system, der interagerer med medarbejdere, og skal registreres med de oplysningspligter,
AI Act art. 50 måtte medføre. Appen viser "✦ Assistent" tydeligt som AI.

## 5. Kontroller og kendte begrænsninger
- **Ubekræftede svar:** Både udledte og forudfyldte svar gemmes som ubekræftede med kilde. Klassifikationen
  bruger dem, men registreringen er ikke "færdig", og den kan ikke synkroniseres, før svarene er bekræftet
  (specs/009).
- **Kun mennesker bekræfter (specs/018):**
  - Assistenten har intet værktøj til at bekræfte svar. Brugeren bekræfter med **Bekræft** i formularen.
  - I `aigov agent` stiller programmet selv et fast ja/nej-spørgsmål efter hvert svar fra assistenten.
  - Et svar, der allerede er ubekræftet, kan ikke gøres bekræftet ved at blive registreret igen som
    "brugerens svar".
  - Restrisiko: modellen kan påstå, at en ny værdi er brugerens eget svar (`user_stated=true`). Den gemmes så
    med kilden `agent`, så den kan skelnes fra formularsvar i revisionssporet.
- **Sessioner** er pr. bruger og system, ligger i hukommelsen, udløber efter 30 minutters inaktivitet og har et
  loft på 200.
- **Prompt injection** via opslagsdata eller brugertekst kan højst føre til forkerte, ubekræftede svar. Den kan
  ikke føre til beslutninger eller synkronisering, fordi værktøjerne ikke findes.
- **Kvalitet:** Der er ingen automatiseret evaluering af assistentens samtaler. Testene dækker værktøjerne uden
  API-kald (`test_audit_report_agent.py`) og vejledningens AI-svar med en falsk klient (`test_guide.py`).

## 5a. Omkostninger og drift
- Forbruget afhænger af antal registreringer.
- "Spørg vejledningen" bruger prompt caching, så vejledningens tekst kun betales fuldt ved første kald i
  cache-vinduet.
- Model og effort kan ændres i `config/settings.yaml` uden kodeændring.

## 6. Modelskift
Modellen er konfiguration (`agent.model`, `guide.model`). Ved skift:
1. Afprøv assistenten på referencescenarierne i `examples/`.
2. Kontrollér, at API-parametrene (`thinking`, `output_config`, betas) understøttes af den nye model.
3. Notér skiftet i driftsloggen.

Klassifikationen påvirkes ikke af modelskift.
