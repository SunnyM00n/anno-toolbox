"""The registry's fill with the reference sheet: the plan's own values stand, measured ones give way, the rest is the
sheet's."""

from __future__ import annotations

from dataclasses import replace

from tests.guiold.guioldfakes import CFakeGame, find, window
from tests.guiold.referencefakes import menu, sheet, shown

from annotoolbox.guiold.fillplans import registry
from annotoolbox.guiold.values import FILES, MEASURED, ESource, SFill


def _run(tmp_path, plan_fills: list[SFill], records: dict, reference: bool = True):
    game = CFakeGame(tmp_path / "game")
    old, dialog = menu(tmp_path / "files", window("PANEL", "A"), window("PANEL", "B"), window("PANEL", "C"))
    plan = game.plan()
    plan = replace(plan, reference=sheet(shown(**records)) if reference else None)
    registry.PLANS["menu"] = lambda _plan: plan_fills
    try:
        return old, registry.fill(old, "menu", dialog, plan)
    finally:
        del registry.PLANS["menu"]


def test_a_dialog_without_the_sheet_is_filled_by_its_plan_alone(tmp_path):
    plan = [SFill("A", "VISIBLE", False, ESource.STORED, FILES, "stored")]
    _, filled = _run(tmp_path, plan, {"A": {"s": 1}, "B": {"s": 0}}, reference=False)
    assert filled.fills == tuple(plan) and filled.disagreements == filled.superseded == ()
    assert find(filled.dialog, "B").props.get("VISIBLE") is None


def test_the_sheet_fills_what_the_plan_does_not_and_a_plan_value_that_is_no_measurement_stands(tmp_path):
    plan = [SFill("A", "VISIBLE", False, ESource.STORED, FILES, "the file's own")]
    _, filled = _run(tmp_path, plan, {"A": {"s": 1}, "B": {"s": 0}})
    assert find(filled.dialog, "A").props["VISIBLE"] == "0" and find(filled.dialog, "B").props["VISIBLE"] == "0"
    assert filled.superseded == ()


def test_a_sheet_value_that_differs_from_the_plans_is_reported_and_not_written(tmp_path):
    plan = [SFill("B", "VISIBLE", True, ESource.GAME_DATA, FILES, "the data's")]
    _, filled = _run(tmp_path, plan, {"B": {"s": 0}})
    assert find(filled.dialog, "B").props["VISIBLE"] == "1"
    assert filled.disagreements == ("MENU/B VISIBLE: the plan gives True, the game held False",)


def test_a_measured_plan_value_is_replaced_by_the_sheets_and_listed(tmp_path):
    old = SFill("C", "VISIBLE", True, ESource.STORED, MEASURED, "hud_greying: from a screenshot")
    _, filled = _run(tmp_path, [old], {"C": {"s": 0}})
    assert find(filled.dialog, "C").props["VISIBLE"] == "0"
    assert filled.superseded == (old,) and old not in filled.fills
