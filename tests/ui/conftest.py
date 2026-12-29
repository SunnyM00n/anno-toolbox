"""The UI tests run with the synthetic menu's two missions on the mission map's whitelist (the real one is empty until a
mission's map is tested in the game: ``menudata2070.TESTED_MISSIONS``); a test of the empty default undoes it."""

import pytest


SYNTHETIC_MISSIONS = frozenset({3001000, 3003000})  # ``tests.ui.menufakes`` MISSION_ONE and MISSION_TWO


@pytest.fixture(scope="module")
def clone_module():
    """``clone_path`` for a module's own module-scoped fixtures (one build under the opt-out)."""
    patch = pytest.MonkeyPatch()
    patch.setenv("ANNO_OWN_WIDGETS", "0")
    yield
    patch.undo()


@pytest.fixture
def clone_path(monkeypatch):
    """The opt-out build (``ANNO_OWN_WIDGETS=0``): the pieces cloned from 117's own instances, until the off branch goes."""
    monkeypatch.setenv("ANNO_OWN_WIDGETS", "0")


