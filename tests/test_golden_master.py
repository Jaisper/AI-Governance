"""Golden master: klassifikationen giver samme resultat for et fast sæt svarkombinationer (specs/019)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("golden_master", ROOT / "scripts" / "golden_master.py")
golden_master = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(golden_master)


def test_classification_matches_golden_master():
    expected = json.loads(golden_master.GOLDEN.read_text(encoding="utf-8"))
    actual = golden_master.compute()
    assert actual.keys() == expected.keys(), "Tilfældene er ændret – kør scripts/golden_master.py --update"
    changed = sorted(k for k in actual if actual[k] != expected[k])
    assert not changed, (
        f"{len(changed)} af {len(actual)} klassifikationer er ændret (fx {changed[:5]}). Er ændringen bevidst, "
        "så kør `python scripts/golden_master.py --update` og forklar ændringen i review."
    )
