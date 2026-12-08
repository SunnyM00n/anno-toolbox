"""The fill plans of the minimap (``minimap``) and the menu bar (``menubuttons``): which buttons the game greys.

``fill_minimap`` and ``fill_menubuttons`` are the entries. The dialogs store every button enabled; the code greys
the ones whose function is not available (docs/ui/old-gui-engine.md, "Fill plans"). Each rule is [M] (``measured``
``hud_greying``): taken from one screenshot of the game, not a known rule.
"""

from __future__ import annotations

from .. import measured
from ..values import ESource, SFill, measured_fill
from .planinput import SPlanInput

DISABLED = "Normal+Disabled"


def _greyed(window: str, source: ESource, why: str) -> SFill:
    return measured_fill(window, "STATE", DISABLED, source, "hud_greying", why)


def fill_minimap(plan: SPlanInput) -> list[SFill]:
    out = []
    if not measured.value("hud_greying"):
        return out
    if plan.state.online is False:
        source = plan.state.source_of("online")
        out += [_greyed(window, source, "needs the server") for window in ("BUDDY_LIST_BUTTON", "CHAT_BUTTON")]
    if plan.state.has_ships is False:
        source = plan.state.source_of("has_ships")
        out.append(_greyed("SELECT_NEXT_SHIP_BUTTON", source, "no ship to select"))
    if plan.state.is_north_locked is not None:
        state = "Checked" if plan.state.is_north_locked else "Normal"
        source = plan.state.source_of("is_north_locked")
        out.append(measured_fill("MINIMAP_FORCE_NORTH", "STATE", state, source, "hud_greying", "the north lock"))
    return out


def fill_menubuttons(plan: SPlanInput) -> list[SFill]:
    if plan.state.is_diplomacy_active is False and measured.value("hud_greying"):
        source = plan.state.source_of("is_diplomacy_active")
        return [_greyed("DIPLOMACYMENU_BUTTON", source, "the diplomacy button is off")]
    return []
