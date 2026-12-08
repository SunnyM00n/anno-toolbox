"""The production menu's fill plan: the name, a farm's field card, a two-material factory and no selection."""

from __future__ import annotations

from tests.guiold.guioldfakes import CATEGORY_TEXT, WARE_STRUCT, CFakeGame, dialog, find, values

from annotoolbox.guiold.fillplans import registry
from annotoolbox.guiold.values import ESource

CARDS = ("PRODUCTION_SINGLE_RESOURCE", "PRODUCTION_TWO_RESOURCES", "PRODUCTION_SIMPLE_RESOURCE")


def _menu() -> str:
    slots = {"PRODUCTION_SINGLE_RESOURCE": ("RESOURCE_1",), "PRODUCTION_TWO_RESOURCES": ("RESOURCE_1", "RESOURCE_2")}
    paths = [f"PRODUCTION_LAYOUT/{card}" for card in CARDS]
    structs = {}
    for card, names in slots.items():
        for name in names:
            path = f"PRODUCTION_LAYOUT/{card}/{name}"
            paths.append(path)
            structs[path] = WARE_STRUCT
    structs["PRODUCT"] = WARE_STRUCT
    paths += ["PRODUCT", "NAME", "MANUFACTORY_OBJECT_BUTTON", "CATEGORY", "BG_GEARWHEELS", "BG_TURBINE"]
    paths += ["PRODUCT_SIMPLE", "PRODUCTION_EFFICIENCY", "STOPPRODUCTION"]
    paths += [f"HEAD_RIGHT_BOX/{name}" for name in ("BUILD_FARMFIELD", "RELOCATE_BUILDING")]
    paths += [f"LARGE_ACTION_BUTTON_BOX/{name}" for name in ("AFFOREST_VERY_LARGE", "AFFOREST_LARGE")]
    paths += ["LARGE_ACTION_BUTTON_BOX/INSTANT_PICKUP_VERY_LARGE"]
    paths += ["LARGE_ACTION_BUTTON_BOX/INSTANT_PICKUP_LARGE/COOLDOWN"]
    return dialog(paths, structs)


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "objectmenu_manufactory", game.parse(_menu()), game.plan(**state))


def test_a_farm_shows_its_fields_and_product(tmp_path):
    filled = _run(tmp_path, selected=110, farm_fields=2, product_amount=0, efficiency=100)
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert find(tree, "NAME").props["TEXTSETTING"]["TEXTGUID"] == "110"
    assert [c.path_id for c in find(tree, "PRODUCTION_LAYOUT").children] == ["PRODUCTION_SINGLE_RESOURCE"]
    slot = "PRODUCTION_SINGLE_RESOURCE/RESOURCE_1/WARE_TYPE"
    assert [c.path_id for c in find(tree, slot).children] == ["FARM_FIELD_BUTTON"]
    assert (
        find(tree, slot + "/FARM_FIELD_BUTTON/AMOUNT_VALUE").props["TEXT"]
        == "<positivevaluedark>2/2</positivevaluedark>"
    )
    assert find(tree, "PRODUCT/WARE_TYPE/WARE/WARE_BUTTON").props["ICONGUID"] == "501"
    assert find(tree, "PRODUCT/WARE_TYPE/WARE/WARE_BUTTON/AMOUNT_VALUE").props["TEXT"] == "0"
    assert find(tree, "PRODUCTION_EFFICIENCY").props["TEXT"] == "100%"
    assert find(tree, "HEAD_RIGHT_BOX/BUILD_FARMFIELD").props["VISIBLE"] == "1"


def test_a_factory_with_two_materials(tmp_path):
    filled = _run(tmp_path, selected=120)
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert [c.path_id for c in find(tree, "PRODUCTION_LAYOUT").children] == ["PRODUCTION_TWO_RESOURCES"]
    assert find(tree, "RESOURCE_2/WARE_TYPE/WARE/WARE_BUTTON").props["ICONGUID"] == "500"
    assert find(tree, "HEAD_RIGHT_BOX/BUILD_FARMFIELD").props["VISIBLE"] == "0"
    assert values(filled.fills, "PRODUCTION_EFFICIENCY", "TEXT") == [None]


def test_the_category_line_is_the_text_the_assets_category_group_names(tmp_path):
    filled = _run(tmp_path, selected=110)
    assert find(filled.dialog, "CATEGORY").props["TEXTSETTING"]["TEXTGUID"] == str(CATEGORY_TEXT)
    assert filled.fills[2].source == ESource.GAME_DATA
    other = _run(tmp_path / "b", selected=120)  # an asset with no category group of its own
    assert values(other.fills, "CATEGORY", "TEXT") == [None]


def test_a_button_is_shown_or_hidden_by_the_state_and_left_alone_without_it(tmp_path):
    shown = _run(tmp_path / "a", selected=110, can_relocate=True, is_paused=True)
    assert find(shown.dialog, "HEAD_RIGHT_BOX/RELOCATE_BUILDING").props["VISIBLE"] == "1"
    assert find(shown.dialog, "STOPPRODUCTION").props["ICONGUID"] == "2600100"  # the pause sign, while stopped
    running = _run(tmp_path / "b", selected=110, can_relocate=False, is_paused=False)
    assert find(running.dialog, "HEAD_RIGHT_BOX/RELOCATE_BUILDING").props["VISIBLE"] == "0"
    assert find(running.dialog, "STOPPRODUCTION").props["ICONGUID"] == "-1"
    unknown = _run(tmp_path / "c", selected=110)
    assert values(unknown.fills, "STOPPRODUCTION", "ICONGUID") == [None]
    assert values(unknown.fills, "HEAD_RIGHT_BOX/RELOCATE_BUILDING", "VISIBLE") == [None]


def test_an_ability_button_is_greyed_or_ready_by_the_state_and_left_alone_without_it(tmp_path):
    for name, (usable, wanted) in {"a": (False, "Normal+Disabled"), "b": (True, "Normal")}.items():
        run = _run(tmp_path / name, selected=110, can_afforest=usable, can_pick_up=usable)
        assert find(run.dialog, "LARGE_ACTION_BUTTON_BOX/AFFOREST_LARGE").props["FILLSTATE"] == wanted
        assert find(run.dialog, "LARGE_ACTION_BUTTON_BOX/INSTANT_PICKUP_LARGE").props["FILLSTATE"] == wanted
    unknown = _run(tmp_path / "c", selected=110)
    assert values(unknown.fills, "LARGE_ACTION_BUTTON_BOX/AFFOREST_LARGE", "STATE") == [None]
    assert values(unknown.fills, "LARGE_ACTION_BUTTON_BOX/INSTANT_PICKUP_LARGE", "STATE") == [None]


def test_an_empty_storage_fills_no_share_of_the_bar(tmp_path):
    bar = "PRODUCT/WARE_TYPE/WARE/WARE_BUTTON/AMOUNT_BAR"
    assert find(_run(tmp_path / "a", selected=110, product_amount=0).dialog, bar).props["CURRENTVALUE"] == "0"
    assert values(_run(tmp_path / "b", selected=110, product_amount=7).fills, bar, "CURRENTVALUE") == [None]


def test_no_selection_or_an_unknown_building_is_a_placeholder(tmp_path):
    for state in ({}, {"selected": 4}):
        filled = _run(tmp_path / str(len(state)), **state)
        assert [f.source for f in filled.fills] == [ESource.PLACEHOLDER]


def test_no_cooldown_ring_shows_while_none_runs(tmp_path):
    filled = _run(tmp_path, selected=110)
    ring = find(filled.dialog, "LARGE_ACTION_BUTTON_BOX/INSTANT_PICKUP_LARGE/COOLDOWN")
    assert ring.props["VISIBLE"] == "0"
