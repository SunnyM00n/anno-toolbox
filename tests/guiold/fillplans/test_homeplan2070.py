"""The home page's fill plan: what shows offline and without a running game, and the overlay's title and notice."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry
from annotoolbox.guiold.values import ESource

PANELS = (
    "CONQUEST_PANEL SHOP_ADDON_PANEL SHOP_PANEL DAILY_QUEST_PANEL WORLD_EVENT_PANEL QUICKSTART_PANEL SCREENSHOT "
    "TOGAME_PANEL SAVEGAME_PANEL LEAVE_GAME_PANEL RESTART_LEVEL_PANEL"
).split()


def _page() -> str:
    paths = list(PANELS) + [f"NEWS_MESSAGE{n}" for n in range(1, 9)]
    for panel, button, state, portrait in (
        ("WORLD_PATRON_PANEL", "WORLD_PATRON_BUTTON", "WORLD_PATRON_STATE", "WORLD_PATRON_PORTRAIT"),
        ("SENATE_PANEL", "SENATE_BUTTON", "SENATE_STATE", "SENATE_PORTRAIT"),
    ):
        paths += [f"{panel}/{button}/DESCRIPTION", f"{panel}/{button}/{state}", portrait]
    return dialog(paths)


def _overlay() -> str:
    paths = [
        "TITLEBAR/TITLES/01_OPTIONS",
        "TITLEBAR/TITLES/00_HOME",
        "PLAYER_NAME",
        "PLAYER_PORTRAIT",
        "DATE",
        "VERSION",
    ]
    paths += ["LEFT/TOOLBAR/COMMUNITY", "BOTTOM/TOOLBAR/CHAT_BUTTON", "BOTTOM/TOOLBAR/BUDDYLIST_BUTTON"]
    return dialog(paths)


def _run(tmp_path, name, text, has_addon=True, **state):
    game = CFakeGame(tmp_path, has_addon)
    filled = registry.fill(game.m_files, name, game.parse(text), game.plan(**state))
    assert not filled.missed, filled.missed
    return filled


def test_offline_without_a_game(tmp_path):
    tree = _run(tmp_path, "main_menu_00_home", _page(), online=False, is_in_game=False).dialog
    for window in ("SHOP_PANEL", "WORLD_EVENT_PANEL", "CONQUEST_PANEL", "SHOP_ADDON_PANEL", "TOGAME_PANEL"):
        assert find(tree, window).props["VISIBLE"] == "0", window
    senate = find(tree, "SENATE_PANEL/SENATE_BUTTON")
    assert senate.props["FILLSTATE"] == "Normal+Disabled"
    assert find(tree, "SENATE_BUTTON/DESCRIPTION").props["TEXTSETTING"]["TEXTGUID"] == "1002770"


def test_online_shows_the_shop_and_the_addon_shop_without_the_addon(tmp_path):
    tree = _run(tmp_path, "main_menu_00_home", _page(), has_addon=False, online=True).dialog
    assert find(tree, "SHOP_PANEL").props["VISIBLE"] == "1"
    assert find(tree, "SHOP_ADDON_PANEL").props["VISIBLE"] == "1"


def test_an_unknown_state_is_marked_and_nothing_is_invented(tmp_path):
    filled = _run(tmp_path, "main_menu_00_home", _page())
    assert "VISIBLE" not in find(filled.dialog, "TOGAME_PANEL").props
    assert any(f.window == "SHOP_PANEL" and f.source == ESource.PLACEHOLDER for f in filled.fills)


def test_the_overlay_shows_the_home_title_and_the_offline_notice(tmp_path):
    tree = _run(tmp_path, "main_menu_overlay", _overlay(), online=False, date="01.01. 10:00").dialog
    assert [c.path_id for c in find(tree, "TITLEBAR/TITLES").children] == ["00_HOME"]
    assert find(tree, "PLAYER_NAME").props["TEXTSETTING"]["TEXTGUID"] == "1000543"
    assert find(tree, "DATE").props["TEXT"] == "01.01. 10:00"
    assert find(tree, "TOOLBAR/COMMUNITY").props["FILLSTATE"] == "Normal+Disabled"


def test_the_quick_start_shows_with_a_game_to_continue_and_is_left_alone_without_the_state(tmp_path):
    kept = _run(tmp_path / "a", "main_menu_00_home", _page(), can_continue=True)
    assert find(kept.dialog, "QUICKSTART_PANEL").props["VISIBLE"] == "1"
    hidden = _run(tmp_path / "b", "main_menu_00_home", _page(), can_continue=False)
    assert find(hidden.dialog, "QUICKSTART_PANEL").props["VISIBLE"] == "0"
    unknown = _run(tmp_path / "c", "main_menu_00_home", _page())
    assert any(f.window == "QUICKSTART_PANEL" and f.source == ESource.PLACEHOLDER for f in unknown.fills)
