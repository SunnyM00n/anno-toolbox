"""The fill plans of the object menus that share one shape: the head, the open tab and the info strip
(docs/ui/2070/object-menus-1.md, "What the preview fills").

``fill_warehouse``, ``fill_ark``, ``fill_marketplace``, ``fill_statistic_building``, ``fill_public``,
``fill_resource`` and ``fill_monument`` are the entries; ``tab_fills`` also serves the screens, ``trade_box`` the
neutral harbour (``harbourplan2070``).
"""

from __future__ import annotations

from dataclasses import replace

from .. import measured
from ..values import FILES, GAME_RULE, INFERRED, ESource, SFill, measured_fill, placeholder, shown
from .planinput import SPlanInput

# a tab's name -> (the card of the layout, the button that opens it), as the dialog files name them [F]
WAREHOUSE_TABS = {
    "WARES": ("WARES_PANEL", "WARES_TAB"),
    "ITEMS": ("ITEMS_PANEL", "ITEMS_TAB"),
    "TRADE": ("PASSIVETRADE_PANEL", "TRADE_TAB"),
}
ARK_TABS = {
    "STORAGE": ("STORAGE_PANEL", "STORAGE_TAB"),
    "UPGRADE": ("UPGRADE_PANEL", "UPGRADE_TAB"),
    "POLITICS": ("POLITICS_PANEL", "POLTITCS_TAB"),  # the file's spelling
}
CITY_TABS = {
    "POPULATION": ("POPULATION", "POPULATION_TAB"),
    "ECO": ("ECO_PAGE", "ECO_TAB"),
    "ENERGY": ("ENERGY_PAGE", "ENERGY_TAB"),
}
STATISTIC_TABS = {
    "PRODUCTION": ("PRODUCTION_PAGE", "PRODUCTION_TAB"),
    "ECO": ("ECO_PAGE", "ECO_TAB"),
    "ENERGY": ("ENERGY_PAGE", "ENERGY_TAB"),
}
ARK_HEADLINES = {"SPECIAL_DELIVERY": 1412020, "WARE": 1412021}  # set by the headlines' Create scripts [F]
# the population page's labels hold a tag that names these texts [F]
CITY_LABELS = {"TAX_INCOME": 1408030, "RESIDENCES": 1408031}
# the time of day -> its button, by the ambient each one sets [F]
LIGHT_BUTTONS = {"NIGHT": "BOX/BUTTON2", "DUSK": "BOX/BUTTON3", "DAWN": "BOX/BUTTON1", "NOON": "BOX/BUTTON4"}
# the stage -> (card, its text card, the looks of ARM, SELECT_TARGET and LAUNCH)
GREY = "Normal+Disabled"
LAUNCHER_STAGES = {
    "IDLE": ("IDLE_CARD", "", "Normal", GREY, GREY),
    "BUILDING": ("IN_PROGRESS_CARD", "ARM_TEXT", GREY, GREY, GREY),
    "TARGET": ("IN_PROGRESS_CARD", "CHOOSE_TARGET_TEXT", "Checked", "Normal", GREY),
    "ARMED": ("IN_PROGRESS_CARD", "MISSILE_READY_TEXT", "Checked", "Checked", "Normal"),
    "COOLING": ("COOLDOWN_CARD", "", "Normal", GREY, GREY),
}
LAUNCHER_MOST = 409600  # the five bars' MAXVALUE in the dialog [F]
RESOURCE_ROWS = 10  # the free slot's bars in the dialog [F]
QUANTITIES = {1: "QUANTITY_ONE", 10: "QUANTITY_TEN", -1: "QUANTITY_INF"}  # SetLoadQuantity in the dialogs [F]
STRIP_TEXTS = {  # the strip's label -> the state's key of its number
    "MAINTENANCE_TEXT": "maintenance",
    "ENERGY_TEXT": "energy",
    "ECOCOST_TEXT": "eco",
    "STORAGE_TEXT": "storage",
    "TRANSPORTERS_TEXT": "carts",
}


def tab_fills(plan: SPlanInput, layout: str, tabs: dict[str, tuple[str, str]], default: str) -> list[SFill]:
    """The card the open tab shows and its button checked; ``default`` is the tab a menu opens with [I]."""
    name = plan.state.menu_tab or default
    if name not in tabs:
        return [placeholder(layout, "CARD", f"no tab {name!r} (state field 'menu_tab')")]
    card, button = tabs[name]
    return [
        SFill(layout, "CARD", card, plan.state.source, FILES, "the open tab's card"),
        SFill(button, "STATE", "Checked", plan.state.source, INFERRED, "the open tab"),
    ]


def head_fills(plan: SPlanInput, button: str) -> list[SFill] | None:
    """The head of the selected building; None when the state selects none the data knows."""
    guid = plan.state.selected
    if guid is None or plan.data.asset(guid) is None:
        return None
    return plan.object_head(guid, button)


def _no_selection() -> list[SFill]:
    return [placeholder("NAME", "TEXT", "no object is selected (state field 'selected')")]


def _quantity_fills(plan: SPlanInput) -> list[SFill]:
    quantity = plan.state.load_quantity
    chosen = None if quantity is None else QUANTITIES.get(quantity)
    if chosen is None:
        return []
    return [SFill(chosen, "STATE", "Checked", plan.state.source, FILES, "the load quantity")]


def tall_form(button: str) -> SFill:
    """A tall menu shows the very large form of its side button, so the small one goes [I]."""
    return shown(button, False, ESource.STORED, INFERRED, "a tall menu has the very large form")


def trade_box(plan: SPlanInput, small: str = "TRADE_BUTTON_LARGE") -> list[SFill]:
    """The context button left of the menu: only while a ship can trade here [I]."""
    if plan.state.can_trade is None:
        return [placeholder("LARGE_ACTION_BUTTON_BOX", "VISIBLE", "whether a ship can trade here")]
    box = shown("LARGE_ACTION_BUTTON_BOX", plan.state.can_trade, plan.state.source, INFERRED, "a ship to trade with")
    return [box, tall_form(small)]


def _strip_fills(plan: SPlanInput, panel: str, labels: tuple[str, ...]) -> list[SFill]:
    """The info strip, which the file stores hidden: shown with the numbers the state gives."""
    strip = plan.state.strip
    if strip is None:
        return [placeholder(panel, "VISIBLE", "the info strip's numbers (state field 'strip')")]
    out = [shown(panel, True, plan.state.source, INFERRED, "every selected building has its strip")]
    for label in labels:
        value = strip.get(STRIP_TEXTS[label])
        cell = f"{panel}/{label.removesuffix('_TEXT')}/{label}"
        text = None if value is None else plan.number(value)
        out.append(plan.from_state(cell, value, text, "[SEL_HANDLE_...]"))
    points, most = strip.get("hitpoints"), strip.get("max_hitpoints")
    text = None if points is None or most is None else plan.hit_points(points, most)
    out.append(plan.from_state(f"{panel}/HITPOINTS/HITPOINTS_TEXT", text, text, "[SEL_HANDLE_HITPOINTS]"))
    return out


def _tall_tab(plan: SPlanInput) -> list[SFill]:
    """[E] The warehouse's cards keep the largest height the goods card had, so the items and trade tabs are as tall
    as it. The rows those two may add on top are not built."""
    height = plan.data.warehouse_cards_height
    if plan.state.menu_tab not in ("ITEMS", "TRADE") or height is None:
        return []
    return [SFill("MAIN_CARDS", "HEIGHT", height, plan.state.source, GAME_RULE, "the goods card's height")]


def fill_warehouse(plan: SPlanInput) -> list[SFill]:
    head = head_fills(plan, "WAREHOUSE_OBJECT_BUTTON")
    if head is None:
        return _no_selection()
    is_trade = plan.state.menu_tab == "TRADE"
    upgrade = plan.state.can_upgrade
    head += [] if upgrade is None else [shown("UPGRADE_BUTTON", upgrade, plan.state.source, INFERRED, "a next level")]
    labels = ("MAINTENANCE_TEXT", "ENERGY_TEXT", "STORAGE_TEXT", "TRANSPORTERS_TEXT")
    return [
        *head,
        *tab_fills(plan, "MAIN_CARDS", WAREHOUSE_TABS, "WARES"),
        *_tall_tab(plan),
        *_quantity_fills(plan),
        shown("TRANSFER_BUTTONS", not is_trade, plan.state.source, INFERRED, "the trade tab moves no goods"),
        shown("PASSIVE_CATEGORY_BUTTON", is_trade, plan.state.source, INFERRED, "the prices belong to the trade tab"),
        shown("INSTANT_TRADE", False, ESource.STORED, INFERRED, "the delivery service is not running"),
        *trade_box(plan),
        *_strip_fills(plan, "WAREHOUSE_INFO_PANEL", labels),
    ]


def fill_ark(plan: SPlanInput) -> list[SFill]:
    head = head_fills(plan, "ARK_OBJECT_BUTTON")
    if head is None:
        return _no_selection()
    headlines = [
        SFill(f"{name}_HEADLINE/PANEL/LEFT/TEXT", "TEXTGUID", ident, ESource.STORED, FILES, "its Create script")
        for name, ident in ARK_HEADLINES.items()
    ]
    is_loading = bool(plan.state.can_trade)
    return [
        *head,
        *tab_fills(plan, "MAIN_CARDS", ARK_TABS, "STORAGE"),
        *(headlines if plan.state.menu_tab in ("", "STORAGE") else []),
        *_quantity_fills(plan),
        shown("TRANSFER_BUTTONS", is_loading, plan.state.source, INFERRED, "goods move only with a ship"),
        *trade_box(plan),
        *_strip_fills(plan, "INFO_PANEL", ("ENERGY_TEXT", "MAINTENANCE_TEXT", "ECOCOST_TEXT")),
    ]


def _city_totals(plan: SPlanInput) -> list[SFill]:
    """The three totals over the population page; the labels' texts only name other texts in the file."""
    out = [plan.data_text(label, ident, "the text the label names") for label, ident in CITY_LABELS.items()]
    totals = plan.state.totals or {}
    values = {
        "TAX_INCOME_VALUE": totals.get("tax"),
        "RESIDENCES_VALUE": totals.get("houses"),
        "RESULT_VALUE": plan.state.population,
    }
    for window, value in values.items():
        out.append(plan.from_state(window, value, None if value is None else plan.number(value), "the island's total"))
    return out


def fill_marketplace(plan: SPlanInput) -> list[SFill]:
    head = head_fills(plan, "OBJECT_BUTTON")
    if head is None:
        return _no_selection()
    is_population = plan.state.menu_tab in ("", "POPULATION")
    return [
        *head,
        *tab_fills(plan, "MARKETPLACE_PAGES", CITY_TABS, "POPULATION"),
        *(_city_totals(plan) if is_population else []),
    ]


def fill_statistic_building(plan: SPlanInput) -> list[SFill]:
    """The file names its own category; only the name's tag is resolved here."""
    head = head_fills(plan, "OBJECT_BUTTON")
    if head is None:
        return _no_selection()
    return [
        *(item for item in head if item.window != "CATEGORY"),
        *tab_fills(plan, "STATISTICBUILDING_PAGES", STATISTIC_TABS, "PRODUCTION"),
        tall_form("STATISTICMENU_BUTTON_LARGE"),
    ]


def fill_head_only(plan: SPlanInput) -> list[SFill]:
    """A building whose body the program fills: its head is all the data gives."""
    return head_fills(plan, "OBJECT_BUTTON") or _no_selection()


def _academy(plan: SPlanInput, frame: str) -> list[SFill]:
    """An academy's chosen module has a ``NAME`` window too, so the head's is named from the frame."""
    fills = fill_head_only(plan)
    return [replace(item, window=f"{frame}/NAME") if item.window == "NAME" else item for item in fills]


def fill_academy(plan: SPlanInput) -> list[SFill]:
    return _academy(plan, "OBJECTMENU_ACADEMY")


def fill_academy2(plan: SPlanInput) -> list[SFill]:
    return _academy(plan, "OBJECTMENU_ACADEMY2")


def fill_lighthouse(plan: SPlanInput) -> list[SFill]:
    head = head_fills(plan, "OBJECT_BUTTON")
    if head is None:
        return _no_selection()
    button = LIGHT_BUTTONS.get(plan.state.menu_tab or "NOON")
    if button is None:
        return [*head, placeholder("BOX", "STATE", f"no time of day {plan.state.menu_tab!r} (state field 'menu_tab')")]
    return [*head, SFill(button, "STATE", "Checked", plan.state.source, FILES, "the time of day; noon at first")]


def _launcher_stage(plan: SPlanInput, stage: str) -> list[SFill]:
    """The stage's card, its text and bars, and the three buttons' looks."""
    card, text, *looks = LAUNCHER_STAGES[stage]
    source = plan.state.source
    out = [SFill("INFO_PANEL_CARDS", "CARD", card, source, FILES, "the launcher's stage")]
    if measured.value("launcher_button_looks"):  # [M] the five stage shots
        out += [
            measured_fill(button, "STATE", look, source, "launcher_button_looks", "the stage's look")
            for button, look in zip(("ARM", "SELECT_TARGET", "LAUNCH"), looks, strict=True)
        ]
    lit = 1 if stage == "ARMED" else 0
    out.append(SFill("BACKGROUND_LIGHT", "ALPHA", lit, source, INFERRED, "the lights warn while armed"))
    time = plan.state.time_left or None
    if card == "COOLDOWN_CARD":
        out.append(plan.from_state("COOLDOWN_TEXT", time, None, "the time left"))
    if card != "IN_PROGRESS_CARD":
        return out
    out.append(SFill("TEXT_CARDS", "CARD", text, source, FILES, "building, or built"))
    if text == "ARM_TEXT":
        out.append(plan.from_state("TEXT_CARDS/ARM_TEXT", time, None, "[PRODUCTIONTIME]"))
    return out + _launcher_bars(plan, plan.state.build_percent if text == "ARM_TEXT" else 100)


def _launcher_bars(plan: SPlanInput, share: int | None) -> list[SFill]:
    """[E] The five bars share the build's progress in order: each takes what the ones before it leave, up to full."""
    out = []
    for number in range(5):
        bar = f"PROGRESS_BOX/PROGRESS{number + 1}"
        if share is None:
            out.append(placeholder(bar, "CURRENTVALUE", "how far the missile is built"))
            continue
        value = max(0, min(LAUNCHER_MOST, share * LAUNCHER_MOST * 5 // 100 - number * LAUNCHER_MOST))
        out.append(SFill(bar, "CURRENTVALUE", value, plan.state.source, GAME_RULE, "the build's progress"))
    return out


def fill_missile_launcher(plan: SPlanInput) -> list[SFill]:
    head = head_fills(plan, "OBJECT_BUTTON")
    if head is None:
        return _no_selection()
    stage = plan.state.menu_tab or "IDLE"
    if stage not in LAUNCHER_STAGES:
        return [*head, placeholder("INFO_PANEL_CARDS", "CARD", f"no stage {stage!r} (state field 'menu_tab')")]
    return [*head, *_launcher_stage(plan, stage)]


def fill_flotsam(plan: SPlanInput) -> list[SFill]:
    """Something adrift: a name and no category."""
    name = plan.state.object_name
    if not name:
        return _no_selection()
    return [plan.from_state("NAME", name, None, "the object's name")]


def fill_ruin(plan: SPlanInput) -> list[SFill]:
    return head_fills(plan, "RUIN_OBJECT_BUTTON") or _no_selection()


def fill_public(plan: SPlanInput) -> list[SFill]:
    return head_fills(plan, "PUBLICBUILDING_OBJECT_BUTTON") or _no_selection()


def fill_resource(plan: SPlanInput) -> list[SFill]:
    """A free slot: the head, and one bar per deposit of the state."""
    head = head_fills(plan, "OBJECT_BUTTON")
    if head is None:
        return _no_selection()
    deposits = plan.state.deposits
    if deposits is None:
        return [*head, placeholder("CONTENT_BOX", "VISIBLE", "the slot's deposits (state field 'deposits')")]
    bars = [
        shown(f"RESOURCE_INFOBAR{n}", n <= len(deposits), plan.state.source, INFERRED, "one bar per deposit")
        for n in range(1, RESOURCE_ROWS + 1)
    ]
    return [*head, *bars]


def fill_monument(plan: SPlanInput) -> list[SFill]:
    head = head_fills(plan, "OBJECT_BUTTON")
    if head is None:
        return _no_selection()
    efficiency = plan.state.efficiency
    text = None if efficiency is None else f"{plan.number(efficiency)}%"
    return [
        *head,
        plan.pause_sign("STOPPRODUCTION"),
        plan.from_state("PRODUCTION_EFFICIENCY", efficiency, text, "[SEL_BUILDING_EFFICIENCY]"),
    ]
