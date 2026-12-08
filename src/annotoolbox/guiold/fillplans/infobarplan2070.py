"""The fill plan of the info bar (``infobar``): the money and residents, the island in view with its fertilities and
raw materials, electricity, eco balance and the goods slots (docs/ui/2070/info-bar.md).

``fill`` is the entry. What the bar shows of the world comes from the state; the rules are the bar's own.
"""

from __future__ import annotations

from .. import measured
from ..values import FILES, GAME_RULE, INFERRED, ESource, SFill, measured_fill, placeholder, shown
from .planinput import SPlanInput

EMPTY_PANEL = "INFOBAR_RESOURCE_PANEL_TEMPLATE_EMPTY"
FERTILITY_SLOTS = 4
RESOURCE_SLOTS = 10
GOODS_SLOTS = 7
ALWAYS_SHOWN_SLOTS = 2
STRIP = "RESOURCE_RESIZE_PANEL"
WARES_BG = "WARES_PANEL_BG"


def _money(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    out = []
    if state.credits is None:
        out.append(placeholder("CURRENT_MONEY_VIEW", "TEXT", "[WEALTH]: the player's credits"))
    else:
        out.append(plan.from_state("CURRENT_MONEY_VIEW", state.credits, plan.number(state.credits)))
    if state.balance is None:
        out.append(placeholder("CURRENT_PROFIT_VIEW", "TEXT", "[CURRENT_BALANCE]"))
    else:
        tag = "positivevalue" if state.balance >= 0 else "negativevalue"
        text = f"<{tag}>{plan.number(state.balance, is_signed=True)}</{tag}>"
        out.append(plan.from_state("CURRENT_PROFIT_VIEW", state.balance, text, "green or red by sign"))
    licenses = state.licenses
    out.append(
        plan.from_state(
            "CURRENT_ECO_MANPOWER", licenses, None if licenses is None else plan.number(licenses), "[GETRESOURCE 1]"
        )
    )
    population = state.population
    out.append(
        plan.from_state(
            "CURRENT_RESIDENTS_VIEW",
            population,
            None if population is None else plan.number(population),
            "[RESIDENTAMOUNT]",
        )
    )
    return out


def _no_costs() -> list[SFill]:
    """The cost boxes show only while a building is being placed."""
    windows = ["ECO_MANPOWER_SUMMARY_PANEL/BUILDCOSTS", "MONEY_SUMMARY_PANEL/BUILDCOSTS"]
    windows += [f"WARES_PANEL{n}/BUILDCOSTS" for n in range(1, GOODS_SLOTS + 1)]
    return [shown(w, False, ESource.STORED, GAME_RULE, "no building is being placed") for w in windows]


def _fertilities(plan: SPlanInput) -> list[SFill]:
    names = plan.state.fertilities
    if names is None:
        return [placeholder("FERTILITIES_LIST", "VISIBLE", "the island's fertilities")]
    out = []
    for index in range(FERTILITY_SLOTS):
        window = f"FERTILITIES_LIST/FERTILITY_{index + 1}"
        icon = plan.data.icons["FertilityIconGUID"].get(names[index]) if index < len(names) else None
        out.append(shown(window, icon is not None, plan.state.source, GAME_RULE, "one icon per fertility"))
        if icon is not None:
            out.append(SFill(window, "ICONGUID", icon, ESource.GAME_DATA, GAME_RULE, "FertilityIconGUID"))
    return out


def _resources(plan: SPlanInput) -> list[SFill]:
    found = plan.state.resources
    if found is None:
        return [placeholder("RESOURCES_BOXLAYOUT", "VISIBLE", "the island's raw materials")]
    order = plan.data.resource_order
    names = sorted(found, key=lambda name: order.index(name) if name in order else len(order))
    out = [shown("NO_RESOURCES_LABEL", not names, plan.state.source, GAME_RULE, "an island without raw materials")]
    for index in range(RESOURCE_SLOTS):
        window = f"RESOURCE_PANEL{index}"
        icon = plan.data.icons["ResourceIconGUID"].get(names[index]) if index < len(names) else None
        out.append(shown(window, icon is not None, plan.state.source, GAME_RULE, "one button per raw material"))
        if icon is not None:
            out.append(
                SFill(
                    f"{window}/RESOURCE{index}/RESOURCE_ICON",
                    "ICONGUID",
                    icon,
                    ESource.GAME_DATA,
                    GAME_RULE,
                    "ResourceIconGUID",
                )
            )
            out.append(
                placeholder(
                    f"{window}/RESOURCE{index}/RESOURCE_AMOUNT", "TEMPLATE", "the stock picks good, medium or bad"
                )
            )
    return out


def _strip(plan: SPlanInput) -> list[SFill]:
    out = [
        SFill(
            "SHOW_RESOURCES_BUTTON",
            "STATE",
            "Checked" if plan.state.is_strip_open else "Normal",
            plan.state.source,
            GAME_RULE,
            "the fold-out button's state",
        )
    ]
    if not plan.state.is_strip_open:
        out.append(SFill(STRIP, "WIDTH", 0, ESource.STORED, GAME_RULE, "the closed strip is 0 wide"))
        left = measured.value("goods_panel_left")  # [M] the centre panel's stored width, 2 px left of the stored 177
        if left is not None:
            why = "the strip is closed"
            out.append(measured_fill(WARES_BG, "LEFT", left, ESource.STORED, "goods_panel_left", why))
    return out


def _island(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    if state.has_island is None:
        return [placeholder("ISLAND_INFO", "VISIBLE", "whether an island is in view")]
    if not state.has_island:
        return [
            shown("ISLAND_INFO", False, state.source, GAME_RULE, "open sea"),
            SFill("RESOURCES_PANEL", "TEMPLATE", EMPTY_PANEL, state.source, GAME_RULE, "the closed end"),
        ]
    name = plan.from_state("ISLAND_NAME", state.city_name or None, note="[CURRENT_CITY_NAME]")
    eco = [shown("ECOBALANCE_PANEL", not state.is_underwater, state.source, GAME_RULE, "hidden under water")]
    return [name, *_fertilities(plan), *_resources(plan), *_strip(plan), *eco, *_islandbalance(plan)]


def _islandbalance(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    out = []
    if state.energy is None:
        out.append(placeholder("ENERGY_PANEL/ENERGY_VALUE/VALUE", "TEXT", "[ENERGY_DIFFERENCE]"))
    else:
        tag = "positivevalue" if state.energy >= 0 else "negativevalue"
        text = f"<{tag}>{plan.number(state.energy)}</{tag}>"
        out.append(plan.from_state("ENERGY_PANEL/ENERGY_VALUE/VALUE", state.energy, text, "colour by sign [I]"))
    eco = state.eco_balance
    out.append(
        plan.from_state(
            "ECOBALANCE_PANEL/ECOBALANCE_VALUE/VALUE",
            eco,
            None if eco is None else plan.number(eco),
            "[ISLAND_ECOBALANCE]",
        )
    )
    return out


def _goods(plan: SPlanInput) -> list[SFill]:
    slots = plan.state.goods_slots
    out = []
    for index in range(GOODS_SLOTS):
        panel = f"WARES_PANEL{index + 1}"
        product = slots[index] if slots is not None and index < len(slots) else ""
        is_always = index < ALWAYS_SHOWN_SLOTS
        out.append(shown(panel, is_always or bool(product), plan.state.source, GAME_RULE, "slots 1 and 2 always show"))
        out.append(shown(f"{panel}/DROPZONE", False, ESource.STORED, GAME_RULE, "no good is dragged"))
        if not product:
            out.append(
                placeholder(f"{panel}/WARES_VALUE/VALUE", "TEXT", "[CURRENT_INFOBAR_WARE_AMOUNT]: no good known")
            )
            continue
        icon = plan.data.icons["ProductIconGUID"].get(product)
        if icon is not None:
            out.append(
                SFill(
                    f"{panel}/WARES_VALUE/WARE_ICON",
                    "ICONGUID",
                    icon,
                    ESource.GAME_DATA,
                    GAME_RULE,
                    "ProductIconGUID of the slot's good",
                )
            )
        amount = (plan.state.stock or {}).get(product)
        out.append(
            plan.from_state(f"{panel}/WARES_VALUE/VALUE", amount, None if amount is None else plan.number(amount))
        )
    return out


def fill(plan: SPlanInput) -> list[SFill]:
    storage = [
        shown("WARES_BOX", True, plan.state.source, INFERRED, "the island holds the player's storage")
        if plan.state.stock is not None
        else placeholder("WARES_BOX", "VISIBLE", "whether the island holds the player's storage")
    ]
    drops = [shown("WARES_PANEL1/BUILDCOSTS_COOP", False, ESource.STORED, FILES, "stored hidden")]
    return [*_money(plan), *_no_costs(), *_island(plan), *storage, *_goods(plan), *drops]
