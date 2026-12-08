"""The minimap's and the menu bar's fill plans: the buttons the game greys."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry

MINIMAP = ("BUDDY_LIST_BUTTON", "CHAT_BUTTON", "OBJECT_BUTTONS/SELECT_NEXT_SHIP_BUTTON", "OBJECT_BUTTONS/NOTE_BUTTON")
MENU = ("DIPLOMACY_DRAG_BUTTON/DIPLOMACYMENU_BUTTON", "BUILDMENU_DRAG_BUTTON/BUILDMENU_BUTTON")


def _run(tmp_path, name, paths, **state):
    game = CFakeGame(tmp_path)
    filled = registry.fill(game.m_files, name, game.parse(dialog(list(paths))), game.plan(**state))
    assert not filled.missed, filled.missed
    return filled.dialog


def test_offline_the_contacts_and_chat_buttons_and_without_a_ship_the_ship_button_are_greyed(tmp_path):
    tree = _run(tmp_path, "minimap", MINIMAP, online=False, has_ships=False)
    for window in ("BUDDY_LIST_BUTTON", "CHAT_BUTTON", "SELECT_NEXT_SHIP_BUTTON"):
        assert find(tree, window).props["FILLSTATE"] == "Normal+Disabled", window
    assert "FILLSTATE" not in find(tree, "NOTE_BUTTON").props


def test_online_with_a_ship_nothing_is_greyed_and_what_is_unknown_stays_as_stored(tmp_path):
    for state in ({"online": True, "has_ships": True}, {}):
        tree = _run(tmp_path, "minimap", MINIMAP, **state)
        assert all("FILLSTATE" not in widget.props for widget in tree.walk())


def test_without_another_player_the_diplomacy_button_is_greyed(tmp_path):
    tree = _run(tmp_path, "menubuttons", MENU, is_diplomacy_active=False)
    assert find(tree, "DIPLOMACYMENU_BUTTON").props["FILLSTATE"] == "Normal+Disabled"
    assert "FILLSTATE" not in find(tree, "BUILDMENU_BUTTON").props
    unknown = _run(tmp_path, "menubuttons", MENU)
    assert "FILLSTATE" not in find(unknown, "DIPLOMACYMENU_BUTTON").props


def test_the_north_lock_shows_checked_when_on_and_normal_when_off_and_is_left_alone_unknown(tmp_path):
    paths = (*MINIMAP, "MINIMAP_FORCE_NORTH")
    assert (
        find(_run(tmp_path / "a", "minimap", paths, is_north_locked=True), "MINIMAP_FORCE_NORTH").props["FILLSTATE"]
        == "Checked"
    )
    assert (
        find(_run(tmp_path / "b", "minimap", paths, is_north_locked=False), "MINIMAP_FORCE_NORTH").props["FILLSTATE"]
        == "Normal"
    )
    assert "FILLSTATE" not in find(_run(tmp_path / "c", "minimap", paths), "MINIMAP_FORCE_NORTH").props
