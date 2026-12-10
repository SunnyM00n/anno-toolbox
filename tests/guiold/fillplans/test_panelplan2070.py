"""The fill plans of the small panels no capture shows yet: end screen, mission timer, trade popups, code window."""

from __future__ import annotations

import pytest
from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry


def _run(tmp_path, name, paths, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, name, game.parse(dialog(paths)), game.plan(**state))


def _text_id(widget):
    return widget.props["TEXTSETTING"]["TEXTGUID"]


@pytest.mark.parametrize(("outcome", "ident"), [("WON", "1602001"), ("LOST", "1602002")])
def test_the_end_screen_says_how_the_game_ended(tmp_path, outcome, ident):
    filled = _run(tmp_path, "endgame_screen", ["MOVIE_PANEL/LABEL"], menu_tab=outcome)
    assert not filled.missed, filled.missed
    assert _text_id(find(filled.dialog, "MOVIE_PANEL/LABEL")) == ident


def test_an_unknown_outcome_stays_a_placeholder(tmp_path):
    filled = _run(tmp_path, "endgame_screen", ["MOVIE_PANEL/LABEL"])
    assert [(item.window, item.value) for item in filled.fills] == [("MOVIE_PANEL/LABEL", None)]


TIMER = ["TIMER1/TIMER_BOX/TIMER_PANEL/TIMER_VALUE", "TIMER1/TIMER_BOX/TEXT_BAR/PANEL/LEFT/TEXT"]


def test_the_timer_frame_shows_one_timer_with_the_time_the_state_gives(tmp_path):
    filled = _run(tmp_path, "ingame_timer", TIMER, time_left="01:30")
    assert not filled.missed, filled.missed
    assert find(filled.dialog, "TIMER1").props["VISIBLE"] == "1"
    assert find(filled.dialog, TIMER[0]).props["TEXT"] == "01:30"
    unknown = _run(tmp_path, "ingame_timer", TIMER)
    assert [item.value for item in unknown.fills if item.prop == "TEXT"] == [None, None]


PASSIVE = [
    "WARE_PANEL/PASSIVE_WARE/WARE_TYPE/WARE_BUTTON",
    "WARE_PANEL/TRADE_LIMIT_WARE/WARE_TYPE/WARE/WARE_BUTTON",
    "SLIDER_CARDS/AMOUNT_CARD",
    "SLIDER_CARDS/MONEY_CARD",
    "SLIDER_CARDS/TRADE_LIMIT_CARD",
    "VALUE_TEXT",
]


@pytest.mark.parametrize(
    ("kind", "card", "ware"),
    [
        ("PRICE", "MONEY_CARD", "PASSIVE_WARE"),
        ("LIMIT", "TRADE_LIMIT_CARD", "TRADE_LIMIT_WARE"),
        ("", "AMOUNT_CARD", "PASSIVE_WARE"),
    ],
)
def test_the_passive_trade_popup_shows_the_slider_of_what_is_changed(tmp_path, kind, card, ware):
    filled = _run(tmp_path, "popup_passive_trade_modifier", PASSIVE, menu_tab=kind, holds=[[77, 0, 0]])
    assert not filled.missed, filled.missed
    assert [child.path_id for child in find(filled.dialog, "SLIDER_CARDS").children] == [card]
    assert [child.path_id for child in find(filled.dialog, "WARE_PANEL").children] == [ware]
    icons = [item.value for item in filled.fills if item.prop == "ICONGUID"]
    assert icons == [77]


def test_a_popup_of_an_unknown_kind_stays_a_placeholder(tmp_path):
    filled = _run(tmp_path, "popup_passive_trade_modifier", PASSIVE, menu_tab="NOTHING")
    assert [(item.window, item.value) for item in filled.fills] == [("SLIDER_CARDS", None)]


def test_the_route_popup_names_the_ware_and_its_amount(tmp_path):
    name = "popup_traderoute_ware_modifier"
    filled = _run(tmp_path, name, ["WARE_PANEL", "VALUE_TEXT"], holds=[[77, 0, 0]], product_amount=40)
    assert not filled.missed, filled.missed
    assert find(filled.dialog, "WARE_PANEL").props["ICONGUID"] == "77"
    assert find(filled.dialog, "VALUE_TEXT").props["TEXT"] == "40"
    assert [item.value for item in _run(tmp_path, name, ["WARE_PANEL", "VALUE_TEXT"]).fills] == [None, None]


PAGES = [f"PAGES/{page}" for page in ("ADDON_ACTIVATED", "REQUEST_KEY", "ACTIVATION_PROGRESS_PAGE")]


def test_the_code_window_opens_on_the_page_the_file_stores_shown(tmp_path):
    filled = _run(tmp_path, "addon_info", PAGES)
    assert [child.path_id for child in find(filled.dialog, "PAGES").children] == ["REQUEST_KEY"]


def test_the_platform_notice_shows_the_panel_the_state_names(tmp_path):
    paths = ["UPLAY_PANEL/ONLINE", "UPLAY_PANEL/OFFLINE", "UPLAY_PANEL/CONQUEST"]
    filled = _run(tmp_path, "uplay_notification", paths, menu_tab="OFFLINE")
    assert find(filled.dialog, "UPLAY_PANEL/OFFLINE").props["VISIBLE"] == "1"
    assert "VISIBLE" not in find(filled.dialog, "UPLAY_PANEL/ONLINE").props
    assert [item.value for item in _run(tmp_path, "uplay_notification", paths).fills] == [None]


@pytest.mark.parametrize(
    ("name", "button"), [("objectmenu_ruin", "RUIN_OBJECT_BUTTON"), ("objectmenu_academy", "OBJECT_BUTTON")]
)
def test_a_menu_nobody_captured_has_the_shared_head(tmp_path, name, button):
    filled = _run(tmp_path, name, ["NAME", "CATEGORY", button])
    assert [item.value for item in filled.fills] == [None]  # no object selected
    assert name in registry.PLANS


@pytest.mark.parametrize("name", ["objectmenu_academy", "objectmenu_academy2"])
def test_an_academy_names_itself_although_its_list_has_a_name_window_too(tmp_path, monkeypatch, name):
    game = CFakeGame(tmp_path)
    plan = game.plan(selected=110)
    monkeypatch.setattr(plan.data, "asset", lambda guid: object())
    monkeypatch.setattr(plan.data, "category_text", lambda guid: None)
    text = dialog(["NAME", "SELECTED_MODULE/NAME", "CATEGORY", "OBJECT_BUTTON"]).replace(
        "<PATHID>F</PATHID>", f"<PATHID>{name.upper()}</PATHID>", 1
    )
    filled = registry.fill(game.m_files, name, game.parse(text), plan)
    assert not filled.missed, filled.missed
    assert _text_id(filled.dialog.children[0]) == "110"
