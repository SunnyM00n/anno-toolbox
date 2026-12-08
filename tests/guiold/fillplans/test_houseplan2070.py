"""The residence menu's fill plan: the head, the need categories and their bars, the need circle and the footer."""

from __future__ import annotations

import pytest
from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold import measured
from annotoolbox.guiold.fillplans import houseplan2070, registry

CATEGORIES = ("FOOD", "DRINK", "LIFESTYLE", "COMPANY", "ACTIVITY", "PARTICIPATION", "INFORMATION")
BAR = "{}_DEMAND_PANEL/BUTTON/BOXLAYOUT/BUTTON_CONTENT/FULFILMENT_QUOTA"
NAME_LABEL = "SELECTED_DEMAND_CATEGORY_NAME/PANEL/LEFT/TEXT"  # the label inside the text bar
ARC = "HOUSE_SUB_DEMAND_BG{0}/HOUSE_SUB_DEMAND_FULFILLMENT{0}"


def _menu() -> str:
    paths = ["NAME", "CATEGORY", "HOUSE_OBJECT_BUTTON", "HEAD_RIGHT_BOX/BUILDMATERIAL", NAME_LABEL]
    paths += [BAR.format(name) for name in CATEGORIES]
    paths += ["SELECTED_DEMAND_CATEGORY_ICON"]
    paths += [ARC.format(i) for i in range(1, 9)]
    paths += [f"SUB_DEMAND_ICON_BUTTON{i}" for i in range(1, 9)]
    paths += [f"SEPARATOR{i}" for i in range(1, 9)]
    return dialog(paths, {})


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "objectmenu_house", game.parse(_menu()), game.plan(**state))


def _angles(tree, window: str) -> list[str]:
    props = find(tree, window).props
    return [props[name] for name in ("A1", "A2", "B1", "B2")]


def _shown(tree) -> list[str]:
    return [name for name in CATEGORIES if find(tree, f"{name}_DEMAND_PANEL").props.get("VISIBLE") == "1"]


def test_the_level_s_data_picks_the_categories_and_the_state_fills_their_bars(tmp_path):
    filled = _run(tmp_path, selected=130, demands={"FOOD": 100, "ACTIVITY": 0})
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert find(tree, "NAME").props["TEXTSETTING"]["TEXTGUID"] == "130"
    assert _shown(tree) == ["FOOD", "ACTIVITY"]  # Drink is not needed by this level
    assert find(tree, BAR.format("FOOD")).props["CURRENTVALUE"] == "100"
    assert find(tree, NAME_LABEL).props["TEXTSETTING"]["TEXTGUID"] == "2501000"
    assert find(tree, "FOOD_DEMAND_PANEL/BUTTON").props["FILLSTATE"] == "Checked"
    assert find(tree, "HEAD_RIGHT_BOX/BUILDMATERIAL").props["VISIBLE"] == "0"


@pytest.mark.parametrize(("fill", "colour"), [(40, "yellow"), (80, "green"), (0, "green")])
def test_a_bar_is_yellow_below_the_level_s_quota(tmp_path, fill, colour):
    tree = _run(tmp_path, selected=130, demands={"FOOD": fill}).dialog
    assert find(tree, BAR.format("FOOD")).props["BACKGROUND"].endswith(f"_{colour}.bkg")


@pytest.mark.parametrize(("state", "colour", "value"), [(1, "red", "90"), (2, "yellow", "90"), (3, "green", "90"),
                                                       (0, "", "0")])  # fmt: skip
def test_a_need_s_state_picks_the_bar_s_picture_where_the_state_gives_it(tmp_path, state, colour, value):
    tree = _run(tmp_path, selected=130, demands={"FOOD": 90}, demand_states={"FOOD": state}).dialog
    bar = find(tree, BAR.format("FOOD")).props
    assert bar["CURRENTVALUE"] == value
    assert bar.get("BACKGROUND", "") == (houseplan2070.BAR_PICTURE.format(colour) if colour else "")


def test_the_circle_splits_the_half_ring_by_whole_percents_and_the_last_part_ends_it():
    assert houseplan2070.part_edges([80, 20]) == [(-90, 54), (54, 90)]
    assert houseplan2070.part_edges([1, 1, 1]) == [(-90, -30), (-30, 28), (28, 90)]


def test_a_state_may_say_a_bar_is_red(tmp_path):
    tree = _run(tmp_path, selected=130, demands={"FOOD": 10}, red_demands=["FOOD"]).dialog
    assert find(tree, BAR.format("FOOD")).props["BACKGROUND"].endswith("_red.bkg")


def test_the_circle_has_the_level_s_goods_heaviest_first_in_their_own_colours(tmp_path):
    filled = _run(tmp_path, selected=130, demands={"FOOD": 80}, goods_met={"Tools": 100, "Granulate": 40})
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert _angles(tree, ARC.format(1)) == ["-90", "-90", "-90", "54"]  # Tools: 80 of 100
    assert _angles(tree, "HOUSE_SUB_DEMAND_BG2") == ["54", "54", "54", "90"]
    assert [find(tree, ARC.format(i)).props["CURRENTVALUE"] for i in (1, 2)] == ["100", "40"]
    assert [find(tree, ARC.format(i)).props["RGBCOLOR"] for i in (1, 2)] == ["-1", "-2"]
    assert [find(tree, f"SUB_DEMAND_ICON_BUTTON{i}").props["ICONGUID"] for i in (1, 2)] == ["500", "501"]
    assert [find(tree, f"HOUSE_SUB_DEMAND_BG{i}").props["VISIBLE"] for i in (2, 3, 8)] == ["1", "0", "0"]
    assert [find(tree, f"SEPARATOR{i}").props["VISIBLE"] for i in (1, 2)] == ["1", "0"]
    assert find(tree, "SEPARATOR1").props["ROTATION"] == "54"


def test_a_public_category_is_the_building_of_the_house_s_faction_in_one_part(tmp_path):
    state = {"demands": {"ACTIVITY": 100}, "selected_demand": "ACTIVITY"}
    tree = _run(tmp_path, selected=130, **state).dialog
    assert find(tree, "SUB_DEMAND_ICON_BUTTON1").props["ICONGUID"] == "140"  # not the Tycoons' 141
    assert find(tree, ARC.format(1)).props["RGBCOLOR"] == str(measured.value("building_need_tint"))
    assert find(tree, ARC.format(1)).props["CURRENTVALUE"] == "100"
    icon = find(tree, "SUB_DEMAND_ICON_BUTTON1").props["EXTENT"]
    assert (icon["LEFT"], icon["TOP"]) == ("110", "17")  # centred 35 below the arc's top


def test_the_circles_tints_are_colors_the_files_reader_knows(tmp_path):
    files = CFakeGame(tmp_path).m_files
    tints = (measured.value("building_need_tint"), measured.value("open_need_tint"))
    assert [files.color(str(tint)) for tint in tints] == [(220, 232, 8), (84, 107, 135)]


def test_what_the_state_does_not_know_stays_a_placeholder(tmp_path):
    filled = _run(tmp_path, selected=130)
    marks = {item.window for item in filled.fills if item.value is None}
    assert {BAR.format("FOOD").rsplit("/", 1)[0] + "/FULFILMENT_QUOTA", ARC.format(1)} <= marks


def test_the_info_strip_shows_a_residences_card_with_its_residents(tmp_path):
    texts = [f"{name}/{name}_TEXT" for name in ("BUILDING_INHABITANTS", "LEVEL_INHABITANTS", "HITPOINTS")]
    paths = [f"INFO_CARDS/RESIDENCE/{path}" for path in texts] + ["INFO_CARDS/DEFAULT"]
    game = CFakeGame(tmp_path)
    plan = game.plan(selected=130, house_residents=7, level_residents=1224, level_capacity=1230)
    filled = registry.fill(game.m_files, "objectmenu_buttons", game.parse(dialog(paths)), plan)
    assert not filled.missed, filled.missed
    shown = [find(filled.dialog, f"RESIDENCE/{path}").props["TEXT"] for path in texts]
    assert shown == ["7 / 8", "1.224/1.230", '<font color="20D224">800</font>/<font color="20D224">800</font>']
    assert [child.path_id for child in find(filled.dialog, "INFO_CARDS").children] == ["RESIDENCE"]
    unknown = registry.fill(game.m_files, "objectmenu_buttons", game.parse(dialog(paths)), game.plan(selected=130))
    assert len([item for item in unknown.fills if item.value is None]) == 2


def test_the_chosen_category_names_itself_and_no_selection_is_a_placeholder(tmp_path):
    filled = _run(tmp_path, selected=130, demands={"ACTIVITY": 50}, selected_demand="ACTIVITY")
    assert find(filled.dialog, NAME_LABEL).props["TEXTSETTING"]["TEXTGUID"] == "2501002"
    assert [item.value for item in _run(tmp_path).fills] == [None]
    assert [item.value for item in _run(tmp_path, selected=110).fills] == [None]  # a farm is no residence


def test_an_unknown_selected_category_stays_a_placeholder(tmp_path):
    filled = _run(tmp_path, selected=130, selected_demand="MAGIC")
    assert NAME_LABEL in {item.window for item in filled.fills if item.value is None}


def test_only_a_tint_no_file_gives_is_marked_measured(tmp_path):
    goods = _run(tmp_path / "a", selected=130, demands={"FOOD": 80}, goods_met={"Tools": 100}).fills
    public = _run(tmp_path / "b", selected=130, demands={"ACTIVITY": 100}, selected_demand="ACTIVITY").fills
    for fills, mark, record in ((goods, "I", None), (public, "M", "building_need_tint")):
        (tint,) = [item for item in fills if item.window == ARC.format(1) and item.prop == "RGBCOLOR"]
        assert tint.mark == mark and (record is None or tint.note.startswith(record))
    (ground,) = [item for item in goods if item.window == "HOUSE_SUB_DEMAND_BG1" and item.prop == "RGBCOLOR"]
    assert ground.mark == "M" and ground.note.startswith("open_need_tint")
