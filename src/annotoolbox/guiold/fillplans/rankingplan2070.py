"""The fill plan of the mission ranking (``mission_ranking``; docs/ui/2070/statistics.md, "The mission ranking").

``fill`` is the entry; it fills the score tab.
"""

from __future__ import annotations

from ..values import FILES, INFERRED, ESource, SFill, placeholder, shown
from .planinput import SPlanInput

ROW = "SCORE_LIST/ENTRY1/PANEL/CONTENT"
FOOT = "CONTENT/PANEL/BOTTOM"
BUTTONS = "BOXLAYOUT/BOTTOM"
# the footer's four lines and the text each bar's Create script labels it with [F]
LABELS = {"PLAYING_TIME": 1611000, "MISSION_TYPE": 1611001, "DIFFICULTY": 1611003, "MISSION_NAME": 1611002}


def _footer(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    out = [plan.data_text(f"{FOOT}/{name}_TEXTBAR/PANEL/LEFT/TEXT", guid, "its label") for name, guid in LABELS.items()]
    out.append(plan.from_state(f"{FOOT}/PLAYING_TIME", state.game_time or None, None, "state 'game_time'"))
    out.append(plan.from_state(f"{FOOT}/MISSION_TYPE", state.mission_type or None, None, "state 'mission_type'"))
    out.append(plan.from_state(f"{FOOT}/DIFFICULTY", state.difficulty or None, None, "state 'difficulty'"))
    if state.mission_guid is not None:
        out.append(SFill(f"{FOOT}/MISSION_NAME", "TEXTGUID", state.mission_guid, state.source, note="the mission"))
    else:
        out.append(placeholder(f"{FOOT}/MISSION_NAME", "TEXT", "state 'mission_guid'"))
    return out


def _row(plan: SPlanInput, ranking: list[str]) -> list[SFill]:
    source = plan.state.source
    out = [
        shown(ROW, True, source, INFERRED, "a player's row"),
        plan.from_state(f"{ROW}/NAME", plan.state.player_name or None, None, "state 'player_name'"),
    ]
    tint = plan.state.player_color
    if tint:
        out.append(SFill(f"{ROW}/ICON", "RGBCOLOR", tint, source, INFERRED, "the player's colour"))
    for index, value in enumerate(ranking[:5], start=1):
        bar = f"{ROW}/COLS/BAR{index}"
        out += [
            SFill(bar, "MAXVALUE", 1, ESource.STORED, INFERRED, "one player: the best score"),
            SFill(bar, "CURRENTVALUE", 1, ESource.STORED, INFERRED, "a full bar"),
            plan.from_state(f"{bar}/VALUE", value, None, "the score"),
        ]
        if tint:
            out.append(SFill(bar, "RGBCOLOR", tint, source, INFERRED, "the player's colour"))
    return out


def fill(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    out = _footer(plan)
    out += [
        SFill("TABS/SCORE_TAB", "STATE", "Checked", ESource.STORED, FILES, "its Create script"),
        SFill("SCORE_TITLE/ORDER_BUTTON_6", "STATE", "Checked", ESource.STORED, INFERRED, "sorted by the total"),
    ]
    if state.ranking:
        out += _row(plan, state.ranking)
    if state.is_mission_over:
        out.append(shown(BUTTONS, True, state.source, INFERRED, "the mission is over"))
        out.append(shown(f"{BUTTONS}/CONTINUE", False, state.source, INFERRED, "no playing on in the campaign"))
    return out
