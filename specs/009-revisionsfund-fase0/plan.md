# Plan – 009

## Constitution Check
- I (deterministisk): reglerne er fortsat rene funktioner af svarene. ✔
- II (sporbarhed): nye konklusioner har reference. ✔
- III (konservativ): kernen i featuren – lukker huller, hvor manglende svar gav grønt lys. ✔
- IV (regulering som data): fortolkningerne ligger i `knowledge/rules/classification.yaml`. ✔
- VIII (tests): revisionens scenarier A01, A03, A04, A05 og A11 bliver regressionstests. ✔

## Design
- `knowledge/rules/classification.yaml`: `inherent_profiling`, `prohibition_crosschecks`, `risk_gating`.
- `classification.py`: indlæser reglerne via `knowledge.classification_rules()`; betingelser evalueres mod
  fakta + `answers.<id>` (samme kontekst som DPIA-screeningen).
- Ny risikoklasse `undetermined` (UI: "Ikke fastlagt"); udløser ingen risikobaserede krav.
- `sync.sync()` afviser `apply`, når `missing_required` eller ubekræftede svar findes.
- Nye spørgsmål: `provider_art6_4`, `emotion_medical_safety`, `external_services`.
