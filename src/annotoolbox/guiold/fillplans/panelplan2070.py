"""The fill plans of small panels no screenshot shows yet: the end screen, the mission timer, the two trade popups, the
add-on's code window and the platform notice (docs/ui/old-gui-engine.md, "Preliminary windows").

``fill_endgame``, ``fill_timer``, ``fill_passive_trade``, ``fill_route_ware``, ``fill_addon_info`` and
``fill_platform_notice`` are the entries.
"""

from __future__ import annotations

from ..values import FILES, INFERRED, ESource, SFill, placeholder, shown
from .planinput import SPlanInput

END_TEXTS = {"WON": (1602001, FILES), "LOST": (1602002, INFERRED)}  # the file stores the first; the next text says lost
TIMER = "TIMER1/TIMER_BOX"
# what a passive trade popup changes -> (the slider's card, the ware's card), as the dialog names them [F]
TRADE_KINDS = {
    "AMOUNT": ("AMOUNT_CARD", "PASSIVE_WARE"),
    "PRICE": ("MONEY_CARD", "PASSIVE_WARE"),
    "LIMIT": ("TRADE_LIMIT_CARD", "TRADE_LIMIT_WARE"),
}
# the ware's card -> (its layout's card with the ware, the button inside) [F]
WARE_BUTTONS = {
    "PASSIVE_WARE": ("WARE_BUTTON", "PASSIVE_WARE/WARE_TYPE/WARE_BUTTON"),
    "TRADE_LIMIT_WARE": ("WARE", "TRADE_LIMIT_WARE/WARE_TYPE/WARE/WARE_BUTTON"),
}
CODE_PAGES = {
    "": "REQUEST_KEY",
    "ACTIVATED": "ADDON_ACTIVATED",
    "PROGRESS": "ACTIVATION_PROGRESS_PAGE",
    "DONE": "ADDON_SUCCESSFULL_ACTIVATED_PAGE",  # the file's spelling
}
NOTICES = ("ONLINE", "OFFLINE", "CONQUEST")


def fill_endgame(plan: SPlanInput) -> list[SFill]:
    outcome = plan.state.menu_tab
    if outcome not in END_TEXTS:
        return [placeholder("MOVIE_PANEL/LABEL", "TEXT", "won or lost (state field 'menu_tab': WON or LOST)")]
    ident, mark = END_TEXTS[outcome]
    return [SFill("MOVIE_PANEL/LABEL", "TEXTGUID", ident, plan.state.source, mark, "how the game ended")]


def fill_timer(plan: SPlanInput) -> list[SFill]:
    """The file stores all three timers hidden; the frame is shown while one runs, so the first shows [I]."""
    return [
        shown("TIMER1", True, ESource.STORED, INFERRED, "the frame opens with a timer running"),
        plan.from_state(f"{TIMER}/TIMER_PANEL/TIMER_VALUE", plan.state.time_left or None, None, "the time left"),
        plan.from_state(f"{TIMER}/TEXT_BAR/PANEL/LEFT/TEXT", plan.state.quest_title or None, None, "the timer's name"),
    ]


def _ware_fills(plan: SPlanInput, window: str) -> SFill:
    """The ware the popup is for: the first of the state's ``holds``."""
    holds = plan.state.holds
    if not holds:
        return placeholder(window, "ICONGUID", "the ware (state field 'holds')")
    return SFill(window, "ICONGUID", holds[0][0], plan.state.source, INFERRED, "the ware")


def _amount(plan: SPlanInput) -> SFill:
    amount = plan.state.product_amount
    return plan.from_state("VALUE_TEXT", amount, None if amount is None else plan.number(amount), "the slider's value")


def fill_passive_trade(plan: SPlanInput) -> list[SFill]:
    kind = plan.state.menu_tab or "AMOUNT"
    if kind not in TRADE_KINDS:
        return [placeholder("SLIDER_CARDS", "CARD", f"no popup {kind!r} (state field 'menu_tab')")]
    slider, ware = TRADE_KINDS[kind]
    layout, button = WARE_BUTTONS[ware]
    return [
        SFill("SLIDER_CARDS", "CARD", slider, plan.state.source, INFERRED, "what the popup changes"),
        SFill("WARE_PANEL", "CARD", ware, plan.state.source, INFERRED, "the ware's card for it"),
        SFill(f"{ware}/WARE_TYPE", "CARD", layout, plan.state.source, INFERRED, "a ware, not an empty slot"),
        _ware_fills(plan, button),
        _amount(plan),
    ]


def fill_route_ware(plan: SPlanInput) -> list[SFill]:
    return [_ware_fills(plan, "WARE_PANEL"), _amount(plan)]


def fill_addon_info(plan: SPlanInput) -> list[SFill]:
    """The page the file stores shown is not its first card, so the plan names it [I]."""
    page = CODE_PAGES.get(plan.state.menu_tab)
    if page is None:
        return [placeholder("PAGES", "CARD", f"no page {plan.state.menu_tab!r} (state field 'menu_tab')")]
    return [SFill("PAGES", "CARD", page, ESource.STORED, INFERRED, "the window's open page")]


def fill_platform_notice(plan: SPlanInput) -> list[SFill]:
    panel = plan.state.menu_tab
    if panel not in NOTICES:
        return [placeholder("UPLAY_PANEL", "VISIBLE", f"which notice (state field 'menu_tab': {', '.join(NOTICES)})")]
    return [shown(f"UPLAY_PANEL/{panel}", True, plan.state.source, INFERRED, "the notice the platform sends")]
