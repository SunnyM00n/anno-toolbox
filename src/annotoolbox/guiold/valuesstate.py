"""The game state a 2070 dialog's values are filled for: what no data file holds (the island, the selection, money).

``read_state(path)`` reads a JSON file that describes it (a state file); ``from_save(path, selected)`` takes what a
saved game holds. Every field left out is unknown, and the plans mark it as a placeholder.
A value is [D]: read off a screen or out of a save, which ``SGameState.source_of`` tells apart, and never set to fit.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from pathlib import Path
from typing import get_type_hints

from ..formats import savegame2070
from .values import ESource


class CStateError(ValueError):
    """A state description that is empty, not JSON, not an object or holds a value of the wrong kind."""


@dataclass(frozen=True)
class SGameState:
    """Names are 2070's: factions ``Ecos``, levels ``Ecos1``, products ``Tools``, fertilities ``Wildcard``."""

    source: ESource = ESource.GIVEN
    saved: list[str] | None = None  # the fields whose values came out of a saved game; the others are ``source``'s
    online: bool | None = None
    is_in_game: bool | None = None
    can_continue: bool | None = None  # a last game to continue exists (the home page's quick start)
    addon_owned: bool | None = None  # None: taken from the install's add-on files
    player_name: str = ""
    date: str = ""
    version: str = ""
    # the build menu
    faction: str = "Ecos"
    tab: int = 0
    residents: dict[str, int] | None = None  # population level -> residents
    intermediate_levels: list[str] | None = None  # the unlocks reached, as a save holds them (else: by residents)
    # money and the island in view
    credits: int | None = None
    balance: int | None = None
    licenses: int | None = None
    population: int | None = None
    stock: dict[str, int] | None = None  # product -> whole tons on the island
    has_island: bool | None = None
    is_underwater: bool = False
    city_name: str = ""
    fertilities: list[str] | None = None
    resources: list[str] | None = None
    is_strip_open: bool = False
    goods_slots: list[str] | None = None  # the products of the info bar's slots, in order
    energy: int | None = None
    eco_balance: int | None = None
    has_ships: bool | None = None  # the player owns a ship (the minimap's "next ship" button)
    is_north_locked: bool | None = None  # the minimap's north lock is on (its button shows checked)
    is_diplomacy_active: bool | None = None  # the menu bar's diplomacy button is on (a save's flag)
    # the selected object
    selected: int | None = None  # the building's asset GUID
    product_amount: int | None = None
    farm_fields: int | None = None
    efficiency: int | None = None
    can_relocate: bool | None = None  # the player may move it (the head's relocate button)
    is_paused: bool | None = None  # the player stopped its production
    can_afforest: bool | None = None  # the large afforest button is usable (else it shows greyed)
    can_pick_up: bool | None = None  # the large instant pickup button is usable (else greyed)
    demands: dict[str, int] | None = None  # a residence's need category -> fulfilment in percent
    selected_demand: str = "FOOD"  # the need category the residence menu has open
    goods_met: dict[str, int] | None = None  # its goods -> fulfilment in percent
    red_demands: list[str] | None = None  # and red; every other bar is green
    demand_states: dict[str, int] | None = None  # a need category -> the game's state of it (1 red, 2 yellow, 3 green)
    house_residents: int | None = None  # who lives in the selected residence
    level_residents: int | None = None  # the island's residents of its level
    level_capacity: int | None = None  # the places the island's residences of that level have
    # an object menu's or screen's open tab and what else only the game knows
    menu_tab: str = ""  # the tab or page open, by the fill plan's name for it; "": the one it opens with
    load_quantity: int | None = None  # tons moved per click: 1, 10 or -1 (all)
    can_trade: bool | None = None  # a ship can trade with the selected object
    can_upgrade: bool | None = None  # the selected building has a next level
    totals: dict[str, int] | None = None  # a city centre's island totals: tax, houses
    strip: dict[str, int] | None = None  # the info strip: maintenance, energy, eco, storage, carts, (max_)hitpoints
    output: int | None = None  # a special building's number: electricity, eco effect, shield or share covered
    object_name: str = ""  # the own name of a ship or a trader's harbor
    deposits: list[str] | None = None  # the resources of a free slot
    game_time: str = ""  # the time played, as the game writes it
    is_at_war: bool | None = None  # some parties are at war
    time_left: str = ""  # a running build's or cooldown's remaining time, as the game writes it
    build_percent: int | None = None  # how far a missile is built
    loading_percent: int | None = None  # the loading screen's progress; 100: ready to start
    loading_text: str = ""  # the line on the loading bar
    tip: str = ""  # the loading screen's tip
    mission_number: int | None = None  # the campaign mission's number within its chapter
    mission_guid: int | None = None  # and the asset GUID that names it
    speaker: int | None = None  # the icon GUID of the speaker's emblem in the message's head
    speaker_name: str = ""  # the name the message's head writes
    message: str = ""  # what the character says
    buttons: list[str] | None = None  # the message's buttons: "close", "details", "yes", "no"
    quest_category: str = ""  # the open quest panel: its kind, as the game writes it
    quest_title: str = ""  # its name ("": no panel is open)
    quest_text: str = ""  # the task's words
    quest_goals: list[str] | None = None  # "active:...", "reached:..." or "inactive:..." per goal
    quest_story: str = ""  # what the sender says
    quest_sender: int | None = None  # the icon GUID of the sender's picture
    ranking: list[str] | None = None  # the score screen's five numbers of the player, as written
    mission_type: str = ""  # the score screen's kind of game
    difficulty: str = ""  # and its difficulty
    is_mission_over: bool | None = None  # the score screen ends a mission (its buttons show)
    category: str = ""  # the kind a head writes above the name, where no asset gives it
    offer: list[list[int]] | None = None  # a party's goods: [icon GUID, price, stock]
    has_items: bool | None = None  # it also offers items (the goods and items tabs show)
    strip_card: str = ""  # the info strip's card of an object that is no building of the player's
    strip_attack: str = ""  # a ship's weapon numbers on the strip, as written
    holds: list[list[int]] | None = None  # a ship's holds: [icon GUID or 0, tons (0: an item), capacity]
    sockets: list[list[int]] | None = None  # its item sockets: [item icon GUID or 0, 0, 0]
    ship_action: str = ""  # the context button where the ship is: "build", "load", "trade" or none
    player_color: str = ""  # the player's colour as ``PlayerColor`` writes it (signed ARGB)
    samples: str | None = (
        None  # a named state of sample values some online screens can show (a plan added by a tool; none is built in)
    )

    def source_of(self, name: str) -> ESource:
        """Where the value of the field ``name`` comes from."""
        return ESource.SAVED_GAME if name in (self.saved or ()) else self.source


_PLAIN = {"source"}  # not written in a state file: its origin is the file's


def _is_triple(item: object) -> bool:
    return isinstance(item, list) and len(item) == 3 and all(type(part) is int for part in item)


def _check(name: str, value: object, expected: object) -> object:
    """``value`` as the field ``name`` needs it; the type hint decides what is accepted."""
    kind = str(expected)
    ok = value is None and "None" in kind
    if "bool" in kind:
        ok = ok or isinstance(value, bool)
    elif kind.startswith("<class 'str'>") or kind == "str | None":
        ok = ok or isinstance(value, str)
    elif "dict" in kind:
        ok = ok or isinstance(value, dict) and all(isinstance(item, int) for item in value.values())
    elif "list[list" in kind:
        ok = ok or isinstance(value, list) and all(_is_triple(item) for item in value)
    elif "list" in kind:
        ok = ok or isinstance(value, list) and all(isinstance(item, str) for item in value)
    elif "int" in kind:
        ok = ok or isinstance(value, int) and not isinstance(value, bool)
    if not ok:
        raise CStateError(f"state field {name!r}: {value!r} is not the right kind")
    return value


def state_of(data: object) -> SGameState:
    """A parsed JSON object as a state; unknown keys and wrong kinds are errors."""
    if not isinstance(data, dict):
        raise CStateError("a state is a JSON object")
    hints = get_type_hints(SGameState)
    known = {item.name for item in fields(SGameState)} - _PLAIN
    unknown = sorted(set(data) - known)
    if unknown:
        raise CStateError(f"unknown state fields: {', '.join(unknown)}")
    state = SGameState(**{name: _check(name, value, hints[name]) for name, value in data.items()})  # type: ignore[arg-type]
    if absent := sorted(set(state.saved or ()) - set(data)):
        raise CStateError(f"state field 'saved' names fields the state does not give: {', '.join(absent)}")
    return state


def read_state(path: str | Path) -> SGameState:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CStateError(f"{path}: not a JSON state ({error})") from error
    return state_of(data)


def from_save(path: str | Path, selected: int | None = None) -> SGameState:
    """[D] What a 2070 save holds of the human player's game that a dialog shows (``CSave2070Error`` for a bad file).
    ``selected`` (an asset GUID) asks whether production is stopped, known where all buildings of that asset agree."""
    save = savegame2070.read_bytes(Path(path).read_bytes(), Path(path).name)
    stopped = set(savegame2070.read_stopped(save, selected)) if selected is not None else set()
    return SGameState(
        source=ESource.SAVED_GAME,
        credits=savegame2070.read_money(save),
        is_in_game=True,
        residents=savegame2070.read_residents(save),
        intermediate_levels=savegame2070.read_intermediate_levels(save),
        has_ships=savegame2070.read_ship_count(save) > 0,
        is_diplomacy_active=savegame2070.is_diplomacy_active(save),
        selected=selected,
        is_paused=stopped.pop() if len(stopped) == 1 else None,
    )
