"""The fill plans of the full screens with the money bar on top: the statistics (``statistic_menu``) and diplomacy
(``diplomacy_menu``) (docs/ui/2070/statistics.md and diplomacy.md, "What the preview fills").

``fill_statistics`` and ``fill_diplomacy`` are the entries.
"""

from __future__ import annotations

from ..values import FILES, INFERRED, SFill, placeholder, shown
from .objectmenuplan2070 import tab_fills
from .planinput import SPlanInput

PAGES = ("OUTLINE", "BALANCE", "PRODUCTION", "POPULATION", "BUILDINGS", "VEHICLES", "DIAGRAM")
STATISTIC_PAGES = {name: (f"{name}_PAGE", f"TOP_BUTTONS/{name}") for name in PAGES}  # the file's names [F]
# what is open -> (the body's card, the header's card)
DIPLOMACY_VIEWS = {
    "OWN": ("BODY_PLAYERINFO", "HUMAN_HEADER"),
    "PARTY": ("BODY_PLAYERINFO_CSP", "CSP_HEADER"),
    "OFFER": ("BODY_MESSAGE", "CSP_HEADER"),
}
WAR_LINES = 8


def _money_bar(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    balance = state.balance
    signed = None
    if balance is not None:
        tag = "positivevalue" if balance >= 0 else "negativevalue"  # as the info bar writes it
        signed = f"<{tag}>{plan.number(balance, is_signed=True)}</{tag}>"
    return [
        plan.from_state(
            "CURRENT_MONEY_VIEW",
            state.credits,
            None if state.credits is None else plan.number(state.credits),
            "credits",
        ),
        plan.from_state("CURRENT_PROFIT_VIEW", balance, signed, "balance"),
        plan.from_state(
            "CURRENT_LICENSES",
            state.licenses,
            None if state.licenses is None else plan.number(state.licenses),
            "licences",
        ),
    ]


def _outline(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    numbers = {
        "CREDITS_VALUE": state.credits,
        "LICENCES_VALUE": state.licenses,
        "GLOBAL_POPULATION_VALUE": state.population,
    }
    out = [plan.from_state("GAME_TIME_VALUE", state.game_time or None, None, "the time played")]
    for window, value in numbers.items():
        out.append(plan.from_state(window, value, None if value is None else plan.number(value), "the overview"))
    return out


def fill_statistics(plan: SPlanInput) -> list[SFill]:
    is_outline = plan.state.menu_tab in ("", "OUTLINE")
    return [
        *_money_bar(plan),
        *tab_fills(plan, "PAGES", STATISTIC_PAGES, "OUTLINE"),
        *(_outline(plan) if is_outline else []),
    ]


def _war_lines(plan: SPlanInput) -> list[SFill]:
    """The red lines between the portraits: none in peace; who fights whom is not in the state."""
    if plan.state.is_at_war is not False:
        return [placeholder(f"WAR_LINE{n}", "VISIBLE", "who is at war") for n in range(1, WAR_LINES + 1)]
    return [
        shown(f"WAR_LINE{n}", False, plan.state.source, INFERRED, "no war, no line") for n in range(1, WAR_LINES + 1)
    ]


def fill_diplomacy(plan: SPlanInput) -> list[SFill]:
    view = plan.state.menu_tab or "OWN"
    out = [*_money_bar(plan), *_war_lines(plan)]
    if view not in DIPLOMACY_VIEWS:
        return [*out, placeholder("BODY", "CARD", f"no view {view!r} (state field 'menu_tab')")]
    body, header = DIPLOMACY_VIEWS[view]
    return [
        *out,
        SFill("BODY", "CARD", body, plan.state.source, FILES, "what is open"),
        SFill("HEADER", "CARD", header, plan.state.source, FILES, "yourself or a party"),
    ]
