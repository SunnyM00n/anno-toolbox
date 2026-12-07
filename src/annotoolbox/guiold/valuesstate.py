"""The game state a 2070 dialog's values are filled for: what no data file holds (the island, the selection, money).

``read_state(path)`` reads a JSON file that describes it (a state file); ``from_save(path)`` takes what a
saved game holds. Every field left out is unknown, and the plans mark it as a placeholder.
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
    has_opponents: bool | None = None  # another player shares the session (the menu bar's diplomacy)
    # the selected object
    selected: int | None = None  # the building's asset GUID
    product_amount: int | None = None
    farm_fields: int | None = None
    efficiency: int | None = None
    can_relocate: bool | None = None  # the player may move it (the head's relocate button)
    is_paused: bool | None = None  # the player stopped its production
    can_afforest: bool | None = None  # the large afforest button is usable (else it shows greyed)
    can_pick_up: bool | None = None  # the large instant pickup button is usable (else greyed)
    samples: str | None = (
        None  # a named state of sample values some online screens can show (a plan added by a tool; none is built in)
    )


_PLAIN = {"source"}  # not written in a state file: its origin is the file's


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
    return SGameState(**{name: _check(name, value, hints[name]) for name, value in data.items()})  # type: ignore[arg-type]


def read_state(path: str | Path) -> SGameState:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CStateError(f"{path}: not a JSON state ({error})") from error
    return state_of(data)


def from_save(path: str | Path) -> SGameState:
    """What a 2070 save holds that a dialog shows: the human player's credits (``CSave2070Error`` for a bad file)."""
    save = savegame2070.read_bytes(Path(path).read_bytes(), Path(path).name)
    return SGameState(source=ESource.SAVED_GAME, credits=savegame2070.read_money(save), is_in_game=True)
