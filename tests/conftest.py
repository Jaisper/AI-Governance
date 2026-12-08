from pathlib import Path

import pytest
import yaml

from ai_governance.service import GovernanceService
from ai_governance.store import Store

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def svc(tmp_path):
    return GovernanceService(Store(tmp_path / "t.db"), actor="test")


@pytest.fixture
def load_example():
    def _load(name: str) -> dict:
        return yaml.safe_load((EXAMPLES / name).read_text(encoding="utf-8"))["answers"]
    return _load


@pytest.fixture
def make_system(svc):
    def _make(answers: dict, source="import"):
        s = svc.create()
        system, errors = svc.record_answers(s.id, answers, source=source)
        assert errors == []
        return system
    return _make
