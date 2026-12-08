"""The fill plan of the player's ship (``objectmenu_ship``; docs/ui/2070/object-menus-2.md, "Ship").

``fill`` is the entry; it is the menu of a ship that is not trading, patrolling or on a route.
"""

from __future__ import annotations

from ..values import FILES, GAME_RULE, INFERRED, ESource, SFill, placeholder, shown
from .planinput import SPlanInput

HOLDS, SOCKETS = 6, 4
ONE_ROW = 3  # up to this many holds the code lays them side by side [I]
TRADE_MARKS = ("TENDENCY_UP", "TENDENCY_DOWN", "TRADE_LIMIT")
# state 'ship_action' -> the context button's panel and its button's name
ACTIONS = {
    "build": ("BUILDWAREHOUSE_OFFSET_PANEL", "SHIP_BUILDWAREHOUSE"),
    "load": ("LOADING_OFFSET_PANEL", "SHIP_WAREHOUSE_LOADING"),
    "trade": ("TRADE_OFFSET_PANEL", "SHIP_WAREHOUSE_TRADE"),
}


def _head(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    out = [plan.from_state("NAME", state.object_name, None, "the ship's name")]
    guid = state.selected
    if guid is not None and plan.data.asset(guid) is not None:
        out.append(SFill("SHIP_OBJECT_BUTTON", "ICONGUID", guid, ESource.GAME_DATA, GAME_RULE, "the ship's picture"))
        category = plan.data.category_text(guid)
        if category is not None:
            out.append(plan.data_text("CATEGORY", category, "the ship's kind"))
    if state.category:
        out.append(plan.from_state("CATEGORY", state.category, None, "its kind"))
    return out


def _hold(plan: SPlanInput, number: int, content: list[int] | None) -> list[SFill]:
    slot = f"CARGO_BOX_DEFAULT/SLOT{number}"
    source = plan.state.source
    if content is None:
        return [shown(slot, False, source, INFERRED, "the ship has no such hold")]
    icon, amount, capacity = content
    card = "EMPTY" if not icon else "WARE" if amount else "ITEM"
    out = [
        shown(slot, True, source, INFERRED, "a hold of the ship"),
        SFill(f"{slot}/WARE_TYPE", "CARD", card, source, FILES, "empty, a good or an item"),
    ]
    if card == "WARE":
        button = f"{slot}/WARE_TYPE/WARE/WARE_BUTTON"
        out.append(SFill(button, "ICONGUID", icon, source, INFERRED, "the good"))
        out.append(plan.from_state(f"{button}/AMOUNT_VALUE", amount, plan.number(amount), "its tons"))
        if capacity:
            out.append(SFill(f"{button}/AMOUNT_BAR", "MAXVALUE", capacity, source, INFERRED, "the hold's size"))
            out.append(SFill(f"{button}/AMOUNT_BAR", "CURRENTVALUE", amount, source, INFERRED, "how full it is"))
        for part in TRADE_MARKS:
            out.append(shown(f"{button}/{part}", False, ESource.STORED, INFERRED, "marks of a trade or a trend"))
    elif card == "ITEM":
        out.append(SFill(f"{slot}/WARE_TYPE/ITEM/ITEM_BUTTON", "ICONGUID", icon, source, INFERRED, "the item"))
    return out


def _socket(plan: SPlanInput, number: int, content: list[int] | None) -> list[SFill]:
    socket = f"SOCKET{number}"
    source = plan.state.source
    if content is None:
        return [shown(socket, False, source, INFERRED, "the ship has no such socket")]
    icon = content[0]
    card = "SOCKET_PANEL" if icon else "EMPTY"
    out = [
        shown(socket, True, source, INFERRED, "a socket of the ship"),
        SFill(f"{socket}/SOCKET_BACKGROUND", "CARD", card, source, FILES, "an item or none"),
    ]
    if icon:
        item = f"{socket}/SOCKET_BACKGROUND/SOCKET_PANEL/SOCKET_DRAG_PANEL/SOCKET_ITEM"
        out.append(SFill(item, "ICONGUID", icon, source, INFERRED, "the item"))
    return out


def _context_button(plan: SPlanInput) -> list[SFill]:
    action = plan.state.ship_action
    source = plan.state.source
    if action not in ACTIONS:
        return [shown("LARGE_ACTION_BUTTON_BOX", False, source, INFERRED, "nothing to do where the ship is")]
    out = [shown("LARGE_ACTION_BUTTON_BOX", True, source, INFERRED, "what the place allows")]
    for key, (panel, button) in ACTIONS.items():
        out.append(shown(panel, key == action, source, INFERRED, "one context button"))
        if key == action:
            out.append(shown(f"{button}_LARGE", True, source, INFERRED, "the small form"))
            out.append(shown(f"{button}_VERY_LARGE", False, source, INFERRED, "the small form"))
    return out


def fill(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    if not state.object_name:
        return [placeholder("NAME", "TEXT", "no ship is selected (state field 'object_name')")]
    out = _head(plan)
    out += [
        SFill("PEARL_ROPE_BUTTON_CARD", "CARD", "DEFAULT_CONTEXT_BUTTONS", state.source, INFERRED, "an idle ship"),
        shown("SHIP_SELLSHIP", False, ESource.STORED, INFERRED, "no trading partner"),
        shown("AIRFIELD_PANEL", False, ESource.STORED, INFERRED, "not a carrier"),
        SFill("SHIP_CARDLAYOUT", "CARD", "CARGO_BOX_DEFAULT", state.source, FILES, "not loading or trading"),
    ]
    strip = state.strip
    if strip is not None:
        points, most = strip.get("hitpoints"), strip.get("max_hitpoints")
        health = None if points is None or most is None else plan.hit_points(points, most)
        upkeep = strip.get("maintenance")
        out += [
            shown("VEHICLE", True, state.source, INFERRED, "the ship's strip"),
            plan.from_state(
                "VEHICLE/MAINTENANCE/MAINTENANCE_TEXT", upkeep, None if upkeep is None else plan.number(upkeep)
            ),
            plan.from_state("VEHICLE/ATTACK_POWER/ATTACK_POWER_TEXT", state.strip_attack or None),
            plan.from_state("VEHICLE/HITPOINTS/HITPOINTS_TEXT", health, health),
        ]
    holds = state.holds or []
    if 0 < len(holds) <= ONE_ROW:
        out.append(SFill("CARGO_BOX_DEFAULT", "LINE_ORDER", 0, state.source, INFERRED, "few holds: in rows"))
        out.append(SFill("CARGO_BOX_DEFAULT", "LINECOLUMNCOUNT", len(holds), state.source, INFERRED, "one row"))
    for number in range(1, HOLDS + 1):
        out += _hold(plan, number, holds[number - 1] if number <= len(holds) else None)
    for number in range(1, SOCKETS + 1):
        sockets = state.sockets or []
        out += _socket(plan, number, sockets[number - 1] if number <= len(sockets) else None)
    return out + _context_button(plan)
