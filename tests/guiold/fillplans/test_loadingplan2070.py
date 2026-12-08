"""The loading screen's fill plan: the bar while loading, the start button when ready, one tip, no other players."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry

BAR = "PROGRESS_CONTAINER/LOADING_PROGRESSBAR"
PATHS = [
    "MULTIPLAYERINFO/CLIENT0/LOADING_PROGRESSBAR",
    f"{BAR}/LOADING_PROGRESSBAR_TEXT",
    "PROGRESS_CONTAINER/START_MISSION_PANEL/MAIN_MENU_BUTTON_PANEL",
    "PROGRESS_CONTAINER/REPEAT_INTRO",
    "TIPCONTAINER/TIPLABEL",
]


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "loading_screen", game.parse(dialog(PATHS, {})), game.plan(**state))


def test_while_loading_the_bar_shows_its_share_and_text_and_there_is_no_start_button(tmp_path):
    filled = _run(tmp_path, loading_percent=25, loading_text="Loading ...", tip="A tip.")
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert find(tree, BAR).props["CURRENTVALUE"] == "500"
    assert find(tree, "LOADING_PROGRESSBAR_TEXT").props["TEXT"] == "Loading ..."
    assert find(tree, "TIPLABEL").props["TEXT"] == "A tip."
    hidden = ("MULTIPLAYERINFO", "START_MISSION_PANEL", "MAIN_MENU_BUTTON_PANEL", "REPEAT_INTRO")
    assert [find(tree, name).props["VISIBLE"] for name in hidden] == ["0"] * 4


def test_when_ready_the_start_button_takes_the_bar_s_place(tmp_path):
    filled = _run(tmp_path, loading_percent=100)
    assert find(filled.dialog, BAR).props["VISIBLE"] == "0"
    assert find(filled.dialog, "START_MISSION_PANEL").props["VISIBLE"] == "1"


def test_an_unknown_progress_stays_a_placeholder(tmp_path):
    filled = _run(tmp_path)
    assert [item.value for item in filled.fills] == [None]
