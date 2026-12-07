"""The object menus' info strip: the default card with a building's upkeep, energy, ecology and hit points."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find, values

from annotoolbox.guiold.fillplans import registry
from annotoolbox.guiold.values import ESource

SLOTS = ("MAINTENANCE", "ENERGY", "ECOCOST", "HITPOINTS")


def _strip() -> str:
    paths = [f"INFO_CARDS/{card}/{slot}/{slot}_TEXT" for card in ("DEFAULT", "OTHER") for slot in SLOTS]
    return dialog(paths)


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "objectmenu_buttons", game.parse(_strip()), game.plan(**state))


def test_a_farm_shows_its_upkeep_energy_and_full_hit_points(tmp_path):
    filled = _run(tmp_path, selected=110)
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert [c.path_id for c in find(tree, "INFO_CARDS").children] == ["DEFAULT"]
    assert find(tree, "INFO_CARDS/DEFAULT").props["VISIBLE"] == "1"  # the layout shows the card it holds
    assert find(tree, "MAINTENANCE/MAINTENANCE_TEXT").props["TEXT"] == "-5"
    assert find(tree, "ENERGY/ENERGY_TEXT").props["TEXT"] == "-1"  # 4096 are one unit
    assert find(tree, "ECOCOST/ECOCOST_TEXT").props["TEXT"] == "-"
    assert find(tree, "HITPOINTS/HITPOINTS_TEXT").props["TEXT"] == "1.000/1.000"


def test_a_building_without_numbers_shows_a_dash_and_no_selection_a_placeholder(tmp_path):
    plain = _run(tmp_path / "a", selected=120)
    assert find(plain.dialog, "MAINTENANCE/MAINTENANCE_TEXT").props["TEXT"] == "-"
    assert find(plain.dialog, "ENERGY/ENERGY_TEXT").props["TEXT"] == "-"
    none = _run(tmp_path / "b")
    assert [f.source for f in none.fills] == [ESource.PLACEHOLDER]
    assert values(none.fills, "INFO_CARDS", "CARD") == [None]
