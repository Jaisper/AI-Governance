## Hvad og hvorfor
<!-- Kort beskrivelse. Henvis til spec: specs/NNN-navn/ -->

## Tjekliste (se docs/teknisk/11-kodegennemgang.md)
- [ ] Spec, plan (med Constitution Check) og tasks ligger i `specs/NNN-…/`, og tasks er markeret `[X]`
- [ ] `ruff check .` og `pytest` er grønne i CI (dækning ≥ 80 %)
- [ ] Golden master er uændret – eller opdateret bevidst, og antallet af ændrede klassifikationer er forklaret her
- [ ] Ændres vidensbasen: regelversion, linje i `knowledge/CHANGELOG.md` og `python scripts/build_traceability.py`
- [ ] Nye fakta i `classification.py` er dokumenteret i en `data-model.md`; hver konklusion har `reference`
- [ ] Nye API-ruter er tilføjet i `_ROUTES` i `web/api.py` (FastAPI og demoen bygges derfra)
- [ ] Kun felter i `knowledge/mappings/data_ownership.yaml` sendes til målsystemer
- [ ] Brugervejledningen (`docs/guide/`) og den tekniske dokumentation (`docs/teknisk/`) er opdateret
- [ ] Ingen hemmeligheder, personoplysninger eller prompts i koden, testdata eller beskrivelsen
- [ ] Brugertekst på dansk, kode på engelsk

## Afprøvning
<!-- Hvad er testet, og hvordan (fx browsertjek af server og demo ved ændringer i webfladen) -->

## Gennemgang
<!-- Ændringer i revisionsspor, sikkerhed, klassifikation, service/livscyklus, Claude eller integration (pakke P1–P6)
     gennemgås af en udvikler, der ikke har skrevet ændringen. Vidensbasen kræver desuden Compliance. -->
