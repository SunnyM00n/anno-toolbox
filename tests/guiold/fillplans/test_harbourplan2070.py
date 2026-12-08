"""A neutral party's harbour: its head, the goods it offers in their slots and nothing of a running trade."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import harbourplan2070, registry

SLOT = "TRADE_CARDS/TRADE_WARE_CARDS/TRADE_WARES/TRADE_SLOT"
PATHS = [
    "NAME",
    "CATEGORY",
    "OBJECT_ICON_DRAG_WND",
    "LARGE_ACTION_BUTTON_BOX/NEUTRALBASE_SHIP_TRADE_LARGE",
    "LARGE_ACTION_BUTTON_BOX/NEUTRALBASE_SHIP_TRADE_VERY_LARGE",
    "CARGO_CARDS/CARGO_PANEL",
    "CARGO_CARDS/BLOCKED_CARDLAYOUT",
    "TRADE_CARDS/TRADE_ITEMS",
    "PRODUCT_TYPE_PANEL/WARE_BUTTON",
    *harbourplan2070.NOT_ON_AN_OFFER,
]
PATHS += [f"{SLOT}{n}/BUY_SELL_LAYOUT" for n in range(1, 9)]
PATHS += [f"{SLOT}{n}/WARE_TYPE/WARE/WARE_BUTTON/{name}" for n in range(1, 9) for name in ("PRICE", "AMOUNT")]


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "objectmenu_neutral_base", game.parse(dialog(PATHS, {})), game.plan(**state))


def test_the_offer_fills_the_first_slots_and_hides_the_rest(tmp_path):
    filled = _run(tmp_path, object_name="Refuge", category="Ark", speaker=2600026, offer=[[700, 25, 20], [701, 13, 5]])
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert find(tree, "NAME").props["TEXT"] == "Refuge" and find(tree, "CATEGORY").props["TEXT"] == "Ark"
    assert find(tree, "OBJECT_ICON_DRAG_WND").props["ICONGUID"] == "2600026"
    assert find(tree, f"{SLOT}1/WARE_TYPE/WARE/WARE_BUTTON").props["ICONGUID"] == "700"
    assert find(tree, f"{SLOT}2/WARE_TYPE/WARE/WARE_BUTTON/PRICE").props["TEXT"] == "13"
    assert find(tree, f"{SLOT}2/WARE_TYPE/WARE/WARE_BUTTON/AMOUNT").props["TEXT"] == "5"
    assert [find(tree, f"{SLOT}{n}").props.get("VISIBLE") for n in (1, 2, 3, 8)] == ["1", "1", "0", "0"]
    assert find(tree, f"{SLOT}1/BUY_SELL_LAYOUT").props["VISIBLE"] == "0"
    assert {find(tree, name).props["VISIBLE"] for name in harbourplan2070.NOT_ON_AN_OFFER} == {"0"}
    assert find(tree, "PRODUCT_TYPE_PANEL").props["VISIBLE"] == "0"


def test_a_ship_at_the_harbour_brings_the_small_trade_button(tmp_path):
    tree = _run(tmp_path, object_name="Kontor", offer=[], can_trade=True).dialog
    assert find(tree, "LARGE_ACTION_BUTTON_BOX").props["VISIBLE"] == "1"
    assert find(tree, "NEUTRALBASE_SHIP_TRADE_VERY_LARGE").props["VISIBLE"] == "0"
    assert find(tree, "NEUTRALBASE_SHIP_TRADE_LARGE").props.get("VISIBLE") != "0"


def test_a_party_with_items_keeps_its_two_tabs(tmp_path):
    tree = _run(tmp_path, object_name="Refuge", offer=[], has_items=True).dialog
    assert find(tree, "PRODUCT_TYPE_PANEL").props["VISIBLE"] == "1"
    assert find(tree, "PRODUCT_TYPE_PANEL/WARE_BUTTON").props["FILLSTATE"] == "Checked"
