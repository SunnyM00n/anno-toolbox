"""The fill plan of a neutral party's harbour, Ark or ship (``objectmenu_neutral_base``; docs/ui/2070/
object-menus-1.md, "Neutral base").

``fill`` is the entry.
"""

from __future__ import annotations

from ..values import FILES, INFERRED, ESource, SFill, placeholder, shown
from .objectmenuplan2070 import trade_box
from .planinput import SPlanInput

SLOTS = 8
# pieces of a running trade, of buying shares, or of a second page: not part of a plain offer [I]
NOT_ON_AN_OFFER = (
    "PORTRAIT_PANEL",
    "PAGE_PANEL",
    "NO_WARES",
    "SHARES_PANEL",
    "SHARE_TITLE",
    "CARGO_TITLE",
    "POPUP_BACKGROUND",
    "LARGE_STOCK",
)


def _slot(plan: SPlanInput, number: int, good: list[int] | None) -> list[SFill]:
    slot = f"TRADE_WARES/TRADE_SLOT{number}"
    source = plan.state.source
    if good is None:
        return [shown(slot, False, source, INFERRED, "no good left for this slot")]
    icon, price, amount = good
    button = f"{slot}/WARE_TYPE/WARE/WARE_BUTTON"
    return [
        shown(slot, True, source, INFERRED, "a good on offer"),
        shown(f"{slot}/BUY_SELL_LAYOUT", False, ESource.STORED, INFERRED, "the arrows belong to a running trade"),
        SFill(f"{slot}/WARE_TYPE", "CARD", "WARE", source, FILES, "a good, not an item"),
        SFill(button, "ICONGUID", icon, source, INFERRED, "the good"),
        plan.from_state(f"{button}/PRICE", price, plan.number(price), "its price"),
        plan.from_state(f"{button}/AMOUNT", amount, plan.number(amount), "its stock"),
    ]


def _offer(plan: SPlanInput) -> list[SFill]:
    offer = plan.state.offer
    if offer is None:
        return [placeholder("TRADE_WARES", "VISIBLE", "what the party offers (state field 'offer')")]
    out = [shown(name, False, ESource.STORED, INFERRED, "not on a plain offer") for name in NOT_ON_AN_OFFER]
    for number in range(1, SLOTS + 1):
        out += _slot(plan, number, offer[number - 1] if number <= len(offer) else None)
    has_items = bool(plan.state.has_items)
    out.append(shown("PRODUCT_TYPE_PANEL", has_items, plan.state.source, INFERRED, "tabs where items are offered"))
    return out


def fill(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    if state.object_name:
        out = [plan.from_state("NAME", state.object_name, None, "the object's own name")]
    elif state.selected is not None and plan.data.asset(state.selected) is not None:
        out = [plan.data_text("NAME", state.selected, "the object's name")]
    else:
        return [placeholder("NAME", "TEXT", "no object is selected (state fields 'object_name' or 'selected')")]
    if state.category:
        out.append(plan.from_state("CATEGORY", state.category, None, "its kind"))
    if state.speaker is not None:
        out.append(SFill("OBJECT_ICON_DRAG_WND", "ICONGUID", state.speaker, state.source, INFERRED, "the party"))
    is_items = state.menu_tab == "ITEMS"
    card = "TRADE_ITEMS" if is_items else "TRADE_WARE_CARDS"
    out += [
        SFill("CARGO_CARDS", "CARD", "CARGO_PANEL", state.source, INFERRED, "an offer, not blocked"),
        SFill("TRADE_CARDS", "CARD", card, state.source, FILES, "the open tab"),
    ]
    if state.has_items:
        button = "ITEM_BUTTON" if is_items else "WARE_BUTTON"
        out.append(SFill(f"PRODUCT_TYPE_PANEL/{button}", "STATE", "Checked", state.source, INFERRED, "the open tab"))
    return [*out, *([] if is_items else _offer(plan)), *trade_box(plan, "NEUTRALBASE_SHIP_TRADE_VERY_LARGE")]
