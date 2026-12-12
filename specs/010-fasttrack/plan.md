# Plan – 010

## Constitution Check
- I (deterministisk): fasttracket skriver svar; klassifikationen er uændret. ✔
- II (sporbarhed): hvert stopspørgsmål har begrundelse og hjemmel; svar har kilde `fasttrack` og note. ✔
- III (konservativ): "ved ikke" = henvisning; `pass_answers` er konservative (personoplysninger og
  interaktion med personer antages). ✔
- IV (regulering som data): profiler i `knowledge/intake/fasttrack.yaml`. ✔
- VI (revisionsspor): hændelserne `fasttrack.passed`, `fasttrack.referred`, `fasttrack.rechecked`. ✔
- VIII (tests): hvert stopspørgsmål testes med ja og ved ikke; fasttrack må ikke give mildere klasse. ✔

## Design
- `models.py`: `AnswerSource` + `fasttrack`; ny model `FastTrack` (profile, outcome, checks, reasons,
  at, by, recheck_due); `AISystem.fasttrack`.
- `knowledge.fasttrack_profiles()` + `fasttrack_profile(id)`.
- `fasttrack.py`: `evaluate(profile, checks)` → (passed, reasons); `status(system)` → visning inkl. bortfald
  og overskredet gentjek.
- `service.py`: `start_fasttrack(profile_id, answers, checks)` (opretter system) og
  `recheck_fasttrack(system_id, checks)`.
- API: `GET /api/fasttrack`, `POST /api/fasttrack/{profile_id}`, `POST /api/systems/{id}/fasttrack/recheck`
  (FastAPI + `_ROUTES`).
- `views.state`/`summary`: `fasttrack`-status.
- UI: valgmodal ved "+ Registrér AI-system", side `#/fasttrack/{profil}`, statuskort i systemets
  vurdering/registrering, mærke i inventaret.
