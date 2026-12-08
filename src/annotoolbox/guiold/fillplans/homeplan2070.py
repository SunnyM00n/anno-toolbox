"""The fill plan of the main menu's home page (``main_menu_00_home``) and the overlay over it
(``main_menu_overlay``): which panels show, the offline texts and the title card.

``fill_page`` and ``fill_overlay`` are the entries. Marks [E] rules the game follows, [I] inferred, [M] measured
(docs/ui/old-gui-engine.md, "Fill plans").
"""

from __future__ import annotations

from .. import measured
from ..values import FILES, GAME_RULE, INFERRED, ESource, SFill, measured_fill, placeholder, shown
from .planinput import SPlanInput

NO_ELECTIONS = 1002770  # "Keine laufenden Wahlen." (no election running)
OFFLINE_MODE = 1000543  # "Offline-Modus"
HOME_TITLE = "00_HOME"
GAME_PANELS = ("TOGAME_PANEL", "SAVEGAME_PANEL", "LEAVE_GAME_PANEL", "RESTART_LEVEL_PANEL")
ONLINE_BUTTONS = ("TOOLBAR/COMMUNITY", "TOOLBAR/CHAT_BUTTON", "TOOLBAR/BUDDYLIST_BUTTON")


def _panel(name: str, is_shown: bool, source: ESource, mark: str, note: str) -> SFill:
    return shown(name, is_shown, source, mark, note)


def _game_panels(plan: SPlanInput) -> list[SFill]:
    in_game = plan.state.is_in_game
    if in_game is None:
        return [placeholder(name, "VISIBLE", "whether a game runs is not known") for name in GAME_PANELS]
    return [_panel(name, in_game, plan.state.source, INFERRED, "needs a running game") for name in GAME_PANELS]


def _online_panels(plan: SPlanInput) -> list[SFill]:
    online, source = plan.state.online, plan.state.source
    if online is None:
        return [placeholder("SHOP_PANEL", "VISIBLE", "whether the game is online is not known")]
    out = [_panel("SHOP_PANEL", online, source, GAME_RULE, "shown while online")]
    if not online:
        out.append(_panel("DAILY_QUEST_PANEL", False, source, INFERRED, "its quest comes from the server"))
        out.append(_panel("WORLD_EVENT_PANEL", False, source, INFERRED, "no world event offline"))
        out += _elections(source)
    else:
        out.append(placeholder("WORLD_EVENT_PANEL", "VISIBLE", "the current world event comes from the server"))
    return out


def _elections(source: ESource) -> list[SFill]:
    """Offline, the council and senate rows are greyed and say that no election runs [M] (``measured``)."""
    out = []
    if not measured.value("offline_elections_greyed"):
        return out
    for panel, button, state in (
        ("WORLD_PATRON_PANEL", "WORLD_PATRON_BUTTON", "WORLD_PATRON_STATE"),
        ("SENATE_PANEL", "SENATE_BUTTON", "SENATE_STATE"),
    ):
        description = f"{panel}/{button}/DESCRIPTION"
        ident, row = "offline_elections_greyed", f"{panel}/{button}"
        out.append(measured_fill(description, "TEXTGUID", NO_ELECTIONS, ESource.GAME_DATA, ident, "offline"))
        out.append(measured_fill(row, "STATE", "Normal+Disabled", source, ident, "greyed offline"))
        out.append(measured_fill(f"{row}/{state}", "VISIBLE", False, source, ident, "no election, no result bars"))
    return out


def _quick_start(plan: SPlanInput) -> SFill:
    """The quick start continues the last game: shown where there is one [I: a screenshot of the game shows none and no such row]."""
    if plan.state.can_continue is None:
        return placeholder("QUICKSTART_PANEL", "VISIBLE", "which of the game's fill steps shows it is not read")
    source = plan.state.source_of("can_continue")
    return _panel("QUICKSTART_PANEL", plan.state.can_continue, source, INFERRED, "a last game to continue")


def fill_page(plan: SPlanInput) -> list[SFill]:
    addon = plan.data.has_addon if plan.state.addon_owned is None else plan.state.addon_owned
    fills = [
        _panel("CONQUEST_PANEL", False, ESource.STORED, GAME_RULE, "always hidden"),
        _panel("SHOP_ADDON_PANEL", not addon, ESource.GAME_DATA, GAME_RULE, "shown while the add-on is not owned"),
        _quick_start(plan),
        placeholder("SCREENSHOT", "BACKGROUND", "the last save's picture"),
        placeholder("WORLD_PATRON_PORTRAIT", "BACKGROUND", "the chosen patron's portrait"),
        placeholder("SENATE_PORTRAIT", "BACKGROUND", "the chosen senator's portrait"),
    ]
    fills += [placeholder(f"NEWS_MESSAGE{n}", "VISIBLE", "news comes from the server") for n in range(1, 9)]
    return fills + _game_panels(plan) + _online_panels(plan)


def _titles(source: ESource) -> list[SFill]:
    return [SFill("TITLEBAR/TITLES", "CARD", HOME_TITLE, source, FILES, "the home page is page 00")]


def fill_overlay(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    fills = _titles(ESource.STORED)
    if state.online is None:
        fills.append(placeholder("PLAYER_NAME", "TEXT", "the account's name or the offline notice"))
    elif state.online:
        fills.append(plan.from_state("PLAYER_NAME", state.player_name or None, note="the account's name"))
    else:
        fills.append(plan.data_text("PLAYER_NAME", OFFLINE_MODE, "the offline notice"))
        fills += [SFill(w, "STATE", "Normal+Disabled", state.source, note="needs the server") for w in ONLINE_BUTTONS]
    fills.append(placeholder("PLAYER_PORTRAIT", "BACKGROUND", "the profile's portrait"))
    fills.append(plan.from_state("DATE", state.date or None, note="the system's clock"))
    fills.append(plan.from_state("VERSION", state.version or None, note="the program's version"))
    return fills
