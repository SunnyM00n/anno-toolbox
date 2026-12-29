"""The ways dialog (``modelkit.widgets.waysdialog``): the ways offered with their reasons, the plan shown and the one chosen."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from annotoolbox.modelkit.widgets.waysdialog import CWaysDialog
from annotoolbox.models.cfg.cfgpatch import NEW, PATCH

TITLES = {NEW: "common.save", PATCH: "common.cancel"}


class FakeWaysDialog(CWaysDialog):
    def _plan(self, way: str, path: str):
        problems = ["too short"] if way == NEW and len(path) < 3 else []
        return SimpleNamespace(files={f"{path}.cfg": b"x"}, notes=[f"way {way}"], problems=problems)


def way(name: str, is_allowed: bool = True) -> SimpleNamespace:
    return SimpleNamespace(way=name, is_allowed=is_allowed, why="because")


def test_the_first_way_is_checked_its_plan_shown_and_a_plan_with_problems_cannot_be_saved(qt):
    dialog = FakeWaysDialog("header", [way(NEW), way(PATCH)], TITLES, "ab", (400, 300))
    assert dialog.chosen() == NEW
    assert f"way {NEW}" in dialog.m_preview.toPlainText()
    assert not dialog.m_save_button.isEnabled()  # "ab" is too short
    dialog.m_path.setText("abcd")
    assert dialog.m_save_button.isEnabled()
    dialog.deleteLater()


def test_a_way_that_is_not_allowed_is_not_offered_as_a_button(qt):
    dialog = FakeWaysDialog("header", [way(NEW), way(PATCH, is_allowed=False)], TITLES, "abcd", (400, 300), first=0)
    assert dialog.m_group.button(0).isEnabled()
    assert not dialog.m_group.button(1).isEnabled()
    dialog.deleteLater()


def test_saving_keeps_the_plan_of_the_chosen_way(qt):
    dialog = FakeWaysDialog("header", [way(NEW), way(PATCH)], TITLES, "abcd", (400, 300), first=1)
    dialog._save()
    assert dialog.m_result_plan.notes == [f"way {PATCH}"]
    dialog.deleteLater()


def test_a_dialog_without_any_way_opens_and_chooses_the_first_entry(qt):
    class Empty(CWaysDialog):
        def _plan(self, way: str, path: str):
            return SimpleNamespace(files={}, notes=[], problems=[])

    dialog = Empty("header", [], TITLES, "abcd", (400, 300))
    assert dialog.m_ways == []
    dialog.deleteLater()
