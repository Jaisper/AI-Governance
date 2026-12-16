# Plan – 027 Platformsdækning

| Krav | Hvor |
|---|---|
| FR-1 | `knowledge/intake/fasttrack.yaml` (`platform_coverage`, 10 nye nøgler) |
| FR-2 | `config/settings.example.yaml` |
| FR-3 | Ingen ændring – DORA-ART8 dækkes ikke |
| FR-4 | Ingen kodeændring; `fasttrack.apply_coverage` bruges som før |
| Tests | `tests/test_fasttrack.py`: dækningslisten, kun DORA-ART8 åben, eksempelkonfigurationen har alle nøgler |
| Docs | `docs/guide/03-registrering.md`; `knowledge/CHANGELOG.md`; `CHANGELOG.md` (0.27.0); `docs/traceability.md` |

## Constitution Check
| Princip | Vurdering |
|---|---|
| I. Deterministisk vurdering | Klassifikationen er uændret (golden master 0 af 3.012) |
| II. Sporbarhed | Hver dækning har lovgrundlag (`basis`) og en reference, der logges i revisionssporet |
| III. Konservativ | Kravene gælder stadig. De dækkes kun med reference og kun, mens fasttracket er aktivt |
| IV. Regulering som data | Ja – alt i `fasttrack.yaml` |
| V-VII | Uændret |
| VIII. Testdisciplin | Tests for dækning og for, at kun DORA-ART8 står åben |
