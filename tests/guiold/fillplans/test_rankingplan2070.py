"""The mission ranking: one player's row with full bars, the footer, the buttons of a finished mission."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry

ROW = "SCORE_LIST/ENTRY1/PANEL/CONTENT"
FOOT = "CONTENT/PANEL/BOTTOM"
PATHS = [
    f"{ROW}/NAME",
    f"{ROW}/ICON",
    *[f"{ROW}/COLS/BAR{n}/VALUE" for n in range(1, 6)],
    *[f"{FOOT}/{name}" for name in ("PLAYING_TIME", "MISSION_TYPE", "DIFFICULTY", "MISSION_NAME")],
    *[
        f"{FOOT}/{name}_TEXTBAR/PANEL/LEFT/TEXT"
        for name in ("PLAYING_TIME", "MISSION_TYPE", "DIFFICULTY", "MISSION_NAME")
    ],
    "SCORE_TITLE/ORDER_BUTTON_6",
    "TABS/SCORE_TAB",
    "BOXLAYOUT/BOTTOM/CONTINUE",
]


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "mission_ranking", game.parse(dialog(PATHS, {})), game.plan(**state))


def test_a_finished_mission_has_the_player_s_row_the_footer_and_the_buttons(tmp_path):
    filled = _run(
        tmp_path,
        player_name="Player",
        ranking=["3.694", "2.117", "2.500", "3.918", "12.230"],
        game_time="0:30h",
        mission_type="Campaign",
        difficulty="Normal",
        mission_guid=3003000,
        is_mission_over=True,
    )
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert find(tree, ROW).props["VISIBLE"] == "1" and find(tree, f"{ROW}/NAME").props["TEXT"] == "Player"
    bar = find(tree, f"{ROW}/COLS/BAR5")
    assert bar.props["CURRENTVALUE"] == bar.props["MAXVALUE"]
    assert find(tree, f"{ROW}/COLS/BAR5/VALUE").props["TEXT"] == "12.230"
    assert find(tree, f"{FOOT}/PLAYING_TIME").props["TEXT"] == "0:30h"
    assert find(tree, f"{FOOT}/DIFFICULTY_TEXTBAR/PANEL/LEFT/TEXT").props["TEXTSETTING"]["TEXTGUID"] == "1611003"
    assert find(tree, f"{FOOT}/MISSION_NAME").props["TEXTSETTING"]["TEXTGUID"] == "3003000"
    assert find(tree, "BOXLAYOUT/BOTTOM").props["VISIBLE"] == "1"
    assert find(tree, "BOXLAYOUT/BOTTOM/CONTINUE").props["VISIBLE"] == "0"
    assert find(tree, "ORDER_BUTTON_6").props["FILLSTATE"] == "Checked"
    assert "RGBCOLOR" not in bar.props  # no colour given


def test_the_player_s_colour_tints_the_row_s_emblem_and_bars(tmp_path):
    tree = _run(tmp_path, ranking=["1", "2", "3", "4", "10"], player_color="-1906680").dialog
    assert find(tree, f"{ROW}/ICON").props["RGBCOLOR"] == "-1906680"
    assert find(tree, f"{ROW}/COLS/BAR1").props["RGBCOLOR"] == "-1906680"


def test_during_a_mission_the_buttons_stay_hidden_and_unknown_values_are_placeholders(tmp_path):
    filled = _run(tmp_path)
    windows = {item.window for item in filled.fills if item.value is None}
    assert f"{FOOT}/PLAYING_TIME" in windows and "BOXLAYOUT/BOTTOM" not in {item.window for item in filled.fills}
