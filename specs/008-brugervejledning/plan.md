# Plan – 008 brugervejledning

## Constitution Check
| Princip | Vurdering |
|---|---|
| I Deterministisk vurdering | Guide-svar er rene forklaringer; ingen skrivning til store/klassifikation. ✓ |
| II Sporbarhed | Hvert AI-svar viser kildeafsnit; vejledningen henviser til hjemmel, hvor relevant. ✓ |
| III Konservativ | Claude instrueres i at sige "det står ikke i vejledningen" frem for at gætte. ✓ |
| IV Regulering som data | Vejledningen beskriver brugen; regler/krav bliver i `knowledge/`. ✓ |
| VII Sikker integration | Kun spørgsmål + vejledning sendes; ingen systemdata. Nøgle fra miljø (`make_client`). ✓ |
| VIII Tests | Parser, søgning, API-ruter, fallback uden AI, demo-zip. ✓ |

## Design
- `src/ai_governance/guide.py`: `sections()` (parser markdown fra `docs/guide`), `search(q, limit)`
  (tokenisering, dansk normalisering æ/ø/å, simpel stemming, titelvægt), `GuideAssistant` (Claude, system-prompt
  = hele vejledningen med prompt caching; model/effort fra `config.section("guide")` → fallback `agent`).
- `GovernanceApi(guide_answerer=…)`: injicerbar som `agent_factory`; demoen bruger en, der rejser `AgentUnavailable`.
- Ruter: `GET /api/guide`, `POST /api/guide/ask` (i `_ROUTES` og FastAPI).
- `build_app_zip` medtager `docs/guide/*.md`.
- UI: `viewGuide()` med sidebar-TOC, søgning (debounce → `/api/guide/ask` uden AI-del), "Spørg"-boks
  (med AI), minimal markdown-renderer (overskrifter, afsnit, lister, tabeller, fed/kursiv/kode, interne links).
  Kontekstlinks `guideLink(id)` på skærmene.
