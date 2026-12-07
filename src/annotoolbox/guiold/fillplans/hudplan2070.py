"""The fill plans of the minimap (``minimap``) and the menu bar (``menubuttons``): which buttons the game greys.

``fill_minimap`` and ``fill_menubuttons`` are the entries. The dialogs store every button enabled; the code greys
the ones whose function is not available (docs/ui/old-gui-engine.md, "Fill plans"). Each rule is [I]: taken from one
screenshot of the game (the info bar, menu bar and minimap, offline, with no ship), not a known rule.
"""

from __future__ import annotations

from ..values import INFERRED, SFill
from .planinput import SPlanInput

DISABLED = "Normal+Disabled"


def _greyed(window: str, plan: SPlanInput, note: str) -> SFill:
    return SFill(window, "STATE", DISABLED, plan.state.source, INFERRED, note)


def fill_minimap(plan: SPlanInput) -> list[SFill]:
    out = []
    if plan.state.online is False:
        out += [_greyed(window, plan, "needs the server") for window in ("BUDDY_LIST_BUTTON", "CHAT_BUTTON")]
    if plan.state.has_ships is False:
        out.append(_greyed("SELECT_NEXT_SHIP_BUTTON", plan, "no ship to select"))
    if plan.state.is_north_locked is not None:
        state = "Checked" if plan.state.is_north_locked else "Normal"
        out.append(SFill("MINIMAP_FORCE_NORTH", "STATE", state, plan.state.source, INFERRED, "the toggled north lock"))
    return out


def fill_menubuttons(plan: SPlanInput) -> list[SFill]:
    if plan.state.has_opponents is False:
        return [_greyed("DIPLOMACYMENU_BUTTON", plan, "no other player to deal with")]
    return []
