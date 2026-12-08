"""The build menu's fill plan: groups in the kinds' order, buttons by unlock level, tabs and the faction row."""

from __future__ import annotations

from tests.guiold.guioldfakes import BAR_STRUCT, CFakeGame, dialog, find, values

from annotoolbox.guiold.fillplans import buildmenuplan2070, registry
from annotoolbox.guiold.values import ESource
from annotoolbox.guiold.valuesdata import CGameData
from annotoolbox.sources.overlay import CSourceTree

BOX = "GROUP_BOX{}/BUTTON_BOX_OFFSET/BUTTON_BOX/BUTTON_DRAG{}"


def _menu_dialog() -> str:
    paths = ["PANEL_OFFSET", "PRODUCTION_CHAIN_PANEL", "ORNAMENTAL_BUILDING_PANEL"]
    structs = {}
    for box in (1, 2, 3):
        paths += [BOX.format(box, n) + "/BUILDMENU_BUTTON" for n in range(1, 6)]
        name = f"GROUP_BOX{box}/GROUP_NAME_CONTAINER/GROUP_NAME"
        paths.append(name)
        structs[name] = BAR_STRUCT
    paths += [f"BUILDMENU_TAB_LAYOUT/LABEL{n}/BUILDMENU_TAB_{n - 1}" for n in range(1, 7)]
    return dialog(paths, structs)


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    plan = game.plan(**state)
    filled = registry.fill(game.m_files, "buildmenu", game.parse(_menu_dialog()), plan)
    assert not filled.missed
    return filled


def test_groups_stand_in_the_kinds_order_and_buttons_by_level(tmp_path):
    filled = _run(tmp_path, residents={"Ecos1": 10}, credits=5000, stock={"Tools": 10})
    tree = filled.dialog
    # Infrastructure (4), Harbour (5), DisasterControl (6): the order of the kinds, not of the file
    assert (
        find(tree, "GROUP_BOX1/GROUP_NAME_CONTAINER/GROUP_NAME/PANEL/LEFT/TEXT").props["TEXTSETTING"]["TEXTGUID"]
        == "11"
    )
    assert find(tree, BOX.format(1, 1) + "/BUILDMENU_BUTTON").props["ICONGUID"] == "100"
    assert find(tree, BOX.format(1, 2) + "/BUILDMENU_BUTTON").props["ICONGUID"] == "102"  # 101 needs Intermediate3
    assert find(tree, BOX.format(1, 3)).props["VISIBLE"] == "0"
    assert find(tree, BOX.format(2, 1)).props["VISIBLE"] == "0"  # the harbour entry needs Intermediate2: empty row
    assert find(tree, "GROUP_BOX2").props["VISIBLE"] == "1"
    card = find(tree, BOX.format(3, 1) + "/BUILDMENU_BUTTON")
    assert card.templates == [buildmenuplan2070.CARD_TEMPLATE]
    assert card.props["FILLSTATE"] == "Normal+Disabled"  # neither the card nor a member is unlocked


def test_an_entry_the_player_cannot_pay_is_disabled(tmp_path):
    filled = _run(tmp_path, residents={"Ecos1": 10}, credits=5000, stock={"Tools": 2})
    assert values(filled.fills, BOX.format(1, 2) + "/BUILDMENU_BUTTON", "STATE") == ["Normal+Disabled"]


def test_a_usable_entry_is_enabled_for_the_template_stores_it_disabled(tmp_path):
    filled = _run(tmp_path, residents={"Ecos1": 10}, credits=5000, stock={"Tools": 10})
    assert find(filled.dialog, BOX.format(1, 2) + "/BUILDMENU_BUTTON").props["DISABLE"] == "0"
    unknown = _run(tmp_path / "b", residents={"Ecos1": 10})  # no stock: the dialog's own state stays
    assert "DISABLE" not in find(unknown.dialog, BOX.format(1, 2) + "/BUILDMENU_BUTTON").props


def test_a_warehouse_is_disabled_once_the_player_has_an_island(tmp_path):
    state = {"residents": {"Ecos1": 10}, "credits": 5000, "stock": {"Tools": 10}}
    settled = _run(tmp_path / "a", has_island=True, **state)
    assert values(settled.fills, BOX.format(1, 1) + "/BUILDMENU_BUTTON", "STATE") == ["Normal+Disabled"]
    assert values(settled.fills, BOX.format(1, 2) + "/BUILDMENU_BUTTON", "STATE") == []  # not a warehouse
    free = _run(tmp_path / "b", **state)
    assert values(free.fills, BOX.format(1, 1) + "/BUILDMENU_BUTTON", "STATE") == []


def test_too_little_money_greys_a_button(tmp_path):
    poor = _run(tmp_path, residents={"Ecos1": 10}, credits=1, stock={"Tools": 10})
    assert values(poor.fills, BOX.format(1, 2) + "/BUILDMENU_BUTTON", "STATE") == [
        "Normal+Disabled"
    ]  # 102: 300 credits


def test_a_group_without_a_name_draws_no_bar(tmp_path):
    filled = _run(tmp_path, residents={"Ecos1": 10}, credits=5000, stock={"Tools": 10})
    named = "GROUP_BOX1/GROUP_NAME_CONTAINER/GROUP_NAME/PANEL"
    assert find(filled.dialog, named).props.get("VISIBLE") != "0"
    nameless = [f for f in filled.fills if f.window.endswith("GROUP_NAME/PANEL") and f.prop == "VISIBLE"]
    assert all(f.value is False for f in nameless)


def test_tabs_and_the_faction_row(tmp_path):
    filled = _run(tmp_path, residents={"Ecos1": 10}, tab=0)
    tree = filled.dialog
    assert find(tree, "BUILDMENU_TAB_LAYOUT/LABEL1/BUILDMENU_TAB_0").props["FILLSTATE"] == "Checked"
    assert find(tree, "BUILDMENU_TAB_LAYOUT/LABEL2/BUILDMENU_TAB_1").props["ALPHA"] == "0.498"
    assert find(tree, "BUILDMENU_TAB_LAYOUT/LABEL3").props["VISIBLE"] == "0"  # Level2 needs IntermediateEcos2
    assert find(tree, "PANEL_OFFSET").props["VISIBLE"] == "0"  # one faction


def test_the_levels_a_save_holds_as_reached_decide_over_the_residents(tmp_path):
    state = {"credits": 5000, "stock": {"Tools": 10}}
    reached = _run(tmp_path / "a", residents={"Ecos1": 10}, intermediate_levels=["Intermediate3"], **state)
    assert (
        find(reached.dialog, BOX.format(1, 2) + "/BUILDMENU_BUTTON").props["ICONGUID"] == "101"
    )  # needs Intermediate3
    none = _run(tmp_path / "b", residents={"Ecos1": 10}, intermediate_levels=[], **state)
    assert find(none.dialog, BOX.format(1, 2) + "/BUILDMENU_BUTTON").props["ICONGUID"] == "102"


def test_without_residents_every_entry_shows_and_is_marked(tmp_path):
    filled = _run(tmp_path)
    assert find(filled.dialog, BOX.format(1, 3)).props["VISIBLE"] == "1"
    assert any(f.source == ESource.PLACEHOLDER and f.prop == "STATE" for f in filled.fills)


def test_an_install_without_a_menu_is_a_placeholder(tmp_path):
    game = CFakeGame(tmp_path)
    (tmp_path / "Data0/data/config/game/properties.xml").write_text("<Properties />", encoding="utf-8")
    game.m_data = CGameData(game.m_files, CSourceTree(tmp_path))
    fills = buildmenuplan2070.fill(game.plan())
    assert [(f.source, f.value) for f in fills] == [(ESource.PLACEHOLDER, None)]


def test_the_taken_warehouse_is_marked_as_the_measured_rule(tmp_path):
    state = {"residents": {"Ecos1": 10}, "credits": 5000, "stock": {"Tools": 10}, "has_island": True}
    button = BOX.format(1, 1) + "/BUILDMENU_BUTTON"
    (grey,) = [item for item in _run(tmp_path, **state).fills if item.window == button and item.prop == "STATE"]
    assert grey.mark == "M" and grey.note.startswith("kontor_taken")
