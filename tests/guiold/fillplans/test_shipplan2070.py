"""The ship menu: its strip, as many holds and sockets as the ship has, and the one context button of its place."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry

HOLD = "SHIP_CARDLAYOUT/CARGO_BOX_DEFAULT/SLOT"
ACTIONS = ("BUILDWAREHOUSE_OFFSET_PANEL", "LOADING_OFFSET_PANEL", "TRADE_OFFSET_PANEL")
FORMS = ("SHIP_BUILDWAREHOUSE", "SHIP_WAREHOUSE_LOADING", "SHIP_WAREHOUSE_TRADE")
PATHS = [
    "NAME",
    "CATEGORY",
    "SHIP_OBJECT_BUTTON",
    "SHIP_SELLSHIP",
    "PEARL_ROPE_BUTTON_CARD/DEFAULT_CONTEXT_BUTTONS",
    "PEARL_ROPE_BUTTON_CARD/PATROL_BUTTONS",
    "VEHICLE/MAINTENANCE/MAINTENANCE_TEXT",
    "VEHICLE/ATTACK_POWER/ATTACK_POWER_TEXT",
    "VEHICLE/HITPOINTS/HITPOINTS_TEXT",
    "SHIP_CARDLAYOUT/CARGO_BOX_DEFAULT",
    "AIRFIELD_PANEL",
    *[
        f"{HOLD}{n}/WARE_TYPE/{card}"
        for n in range(1, 7)
        for card in (
            "EMPTY",
            "WARE/WARE_BUTTON/AMOUNT_VALUE",
            "WARE/WARE_BUTTON/AMOUNT_BAR",
            "WARE/WARE_BUTTON/TENDENCY_UP",
            "WARE/WARE_BUTTON/TENDENCY_DOWN",
            "WARE/WARE_BUTTON/TRADE_LIMIT",
            "ITEM/ITEM_BUTTON",
        )
    ],
    *[f"SOCKET{n}/SOCKET_BACKGROUND/{card}" for n in range(1, 5) for card in ("EMPTY", "SOCKET_PANEL/SOCKET_ITEM")],
    *[
        f"LARGE_ACTION_BUTTON_BOX/{panel}/{form}_{size}"
        for panel, form in zip(ACTIONS, FORMS, strict=True)
        for size in ("LARGE", "VERY_LARGE")
    ],
]


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "objectmenu_ship", game.parse(dialog(PATHS, {})), game.plan(**state))


def _card(tree, window):
    return [child.path_id for child in find(tree, window).children]


def test_the_holds_and_sockets_follow_the_ship(tmp_path):
    strip = {"maintenance": -30, "hitpoints": 350, "max_hitpoints": 350}
    filled = _run(
        tmp_path,
        object_name="Atalanta",
        holds=[[700, 40, 0], [701, 0, 0], [0, 0, 0]],
        sockets=[[0, 0, 0]],
        strip=strip,
        strip_attack="20/20/-",
        ship_action="build",
    )
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert find(tree, "NAME").props["TEXT"] == "Atalanta"
    assert [find(tree, f"{HOLD}{n}").props.get("VISIBLE") for n in range(1, 7)] == ["1", "1", "1", "0", "0", "0"]
    assert [_card(tree, f"{HOLD}{n}/WARE_TYPE") for n in (1, 2, 3)] == [["WARE"], ["ITEM"], ["EMPTY"]]
    assert find(tree, f"{HOLD}1/WARE_TYPE/WARE/WARE_BUTTON/AMOUNT_VALUE").props["TEXT"] == "40"
    assert [find(tree, f"SOCKET{n}").props.get("VISIBLE") for n in range(1, 5)] == ["1", "0", "0", "0"]
    assert find(tree, "VEHICLE").props["VISIBLE"] == "1"
    assert find(tree, "BUILDWAREHOUSE_OFFSET_PANEL").props["VISIBLE"] == "1"
    assert find(tree, "LOADING_OFFSET_PANEL").props["VISIBLE"] == "0"
    assert find(tree, "SHIP_BUILDWAREHOUSE_VERY_LARGE").props["VISIBLE"] == "0"
    assert find(tree, "AIRFIELD_PANEL").props["VISIBLE"] == "0"


def test_a_ship_with_nothing_to_do_here_has_no_context_button(tmp_path):
    tree = _run(tmp_path, object_name="A", holds=[], sockets=[]).dialog
    assert find(tree, "LARGE_ACTION_BUTTON_BOX").props["VISIBLE"] == "0"


def test_without_a_ship_the_dialog_says_so(tmp_path):
    filled = _run(tmp_path)
    assert [(item.window, item.value) for item in filled.fills] == [("NAME", None)]


def test_up_to_three_holds_stand_in_one_row_and_a_good_s_bar_shows_its_share(tmp_path):
    tree = _run(tmp_path, object_name="A", holds=[[700, 10, 40], [0, 0, 0], [0, 0, 0]], sockets=[]).dialog
    box = find(tree, "CARGO_BOX_DEFAULT")
    assert (box.props["LINE_ORDER"], box.props["LINECOLUMNCOUNT"]) == ("0", "3")
    bar = find(tree, f"{HOLD}1/WARE_TYPE/WARE/WARE_BUTTON/AMOUNT_BAR")
    assert (bar.props["CURRENTVALUE"], bar.props["MAXVALUE"]) == ("10", "40")
    assert find(tree, f"{HOLD}1/WARE_TYPE/WARE/WARE_BUTTON/TENDENCY_UP").props["VISIBLE"] == "0"
    six = _run(tmp_path / "b", object_name="A", holds=[[0, 0, 0]] * 6, sockets=[]).dialog
    assert "LINECOLUMNCOUNT" not in find(six, "CARGO_BOX_DEFAULT").props
