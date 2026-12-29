"""A scenario's asset list laid over the main list (pattern1800): the lists found, the overlays read, the sheet with
the overlays on its assets, and a list or overlay that does not fit."""

from __future__ import annotations

import pytest
from tests.fakes import FakeTree
from tests.mod.sheet1800fakes import OVERLAY, SCENARIO, sheet_files, sheet_tree

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game1800 import pattern1800


def plant(sheet):
    return next(asset for asset in sheet.assets if asset.guid == 100)


def test_the_scenarios_lists_are_found_by_their_place_under_data():
    tree = sheet_tree(**{"data/eoy21/config/game/assets/scenario/config/export/main/asset/assets.xml": OVERLAY})
    assert pattern1800.scenario_lists(tree) == [
        "data/dlc10/scenario02/config/game/assets/scenario/config/export/main/asset/assets.xml",
        "data/eoy21/config/game/assets/scenario/config/export/main/asset/assets.xml",
    ]
    assert pattern1800.scenario_lists(FakeTree({})) == []


def test_a_scenario_is_named_by_the_folder_above_its_config():
    assert pattern1800.scenario_name(SCENARIO) == "dlc10/scenario02"
    assert (
        pattern1800.scenario_name("data/eoy21/config/game/assets/scenario/config/export/main/asset/assets.xml")
        == "eoy21"
    )


def test_an_overlay_names_its_base_and_holds_the_blocks_it_sets():
    found = pattern1800.read_scenarios(sheet_tree())
    assert list(found) == ["dlc10/scenario02"]
    [overlay] = found["dlc10/scenario02"]
    assert overlay.base_guid == 100
    assert overlay.values["Powerplant"] == {"IndustrializationDistance": "99"}


def test_an_asset_with_no_base_is_no_overlay():
    plain = "<AssetList><Groups><Group><Assets><Asset><Values><Standard /></Values></Asset></Assets></Group></Groups></AssetList>"
    assert pattern1800.read_scenario(sheet_tree(**{SCENARIO: plain}), SCENARIO) == []


def test_the_overlay_wins_where_it_sets_a_value_and_the_sheet_keeps_the_rest():
    sheet = pattern1800.load(sheet_tree())
    laid = pattern1800.lay_over(sheet, pattern1800.read_scenario(sheet_tree(), SCENARIO))
    assert plant(laid).values["Powerplant"]["IndustrializationDistance"] == "99"
    assert plant(laid).values["Cost"] == plant(sheet).values["Cost"]
    assert plant(sheet).values["Powerplant"]["IndustrializationDistance"] != "99"  # the sheet's own is not changed
    assert len(laid.assets) == len(sheet.assets) and laid.index == sheet.index


def test_two_overlays_of_one_asset_are_laid_in_order():
    sheet = pattern1800.load(sheet_tree())
    first, second = (
        pattern1800.SOverlay("a", 100, {"Powerplant": {"IndustrializationDistance": value}}) for value in ("1", "2")
    )
    assert plant(pattern1800.lay_over(sheet, [first, second])).values["Powerplant"]["IndustrializationDistance"] == "2"


def test_an_overlay_of_an_asset_the_list_lacks_is_a_problem_of_the_result():
    sheet = pattern1800.load(sheet_tree())
    laid = pattern1800.lay_over(sheet, [pattern1800.SOverlay("dlc11/scenario03", 999, {"Standard": ""})])
    assert laid.problems == ["dlc11/scenario03: base 999 not found"] and sheet.problems == []
    assert laid.assets == sheet.assets


@pytest.mark.parametrize("text", ["", "<AssetList><Groups>", "not xml at all"])
def test_a_scenario_list_that_does_not_read_raises_the_contract_error_naming_it(text):
    tree = FakeTree(sheet_files(**{SCENARIO: text}))
    with pytest.raises(patterndata.CPatternError, match="assets.xml"):
        pattern1800.read_scenarios(tree)
