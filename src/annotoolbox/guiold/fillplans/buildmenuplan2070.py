"""The fill plan of the build menu (``buildmenu``): the faction row, the tabs, the three group boxes and their
buttons, from the balancing's ``BuildmenuFrame`` and the state's residents (docs/ui/2070/build-menu.md).

``fill`` is the entry. The open card and its panels are closed; with no residents in the state every entry shows.
"""

from __future__ import annotations

from ...sources import buildmenudata2070 as menudata
from .. import measured
from ..values import FILES, GAME_RULE, INFERRED, ESource, SFill, measured_fill, placeholder, shown
from .planinput import SPlanInput

# each faction with the name of its tab's window in 2070's build menu dialog, not the faction list
FACTION_WINDOWS = (("Ecos", "ECO"), ("Tycoons", "TYCOON"), ("Techs", "TECH"))
TABS = ("Others", "Level1", "Level2", "Level3", "Level4", "Ornamental")  # BUILDMENU_TAB_0 .. 5 (the menu's Lua)
# the game's order of the group kinds; the boxes show the first three with entries
KINDS = (
    "Production",
    "ProductionFake",
    "Public",
    "Special",
    "Infrastructure",
    "Harbour",
    "DisasterControl",
    "Ornamental1",
    "Ornamental2",
    "Ornamental3",
)
CARD_ONLY_KINDS = 2  # a card of a kind from this index on is enabled by any of its members
BUTTON_TEMPLATE = "BUILD_BUTTON_TEMPLATE"
CARD_TEMPLATE = "BUILD_BUTTON_PRODUCTION_CHAIN_BUTTON"
CUT_BAR = "data/config/gui/backgrounds/prototype/common_frames/common_textbar_left_cut.bkg"
HALF, DEFAULT = "BUILDMENU_FACTION_BUTTON_PANEL_HALF", "BUILDMENU_FACTION_BUTTON_PANEL_DEFAULT"
BUTTONS_PER_ROW = 5
KONTOR = "Kontor"  # the building type of the harbour warehouse


class _CReach:
    """Which of the data's intermediate levels are reached: those the state names (a save's), else those its residents
    reach; with neither every level counts."""

    def __init__(self, plan: SPlanInput) -> None:
        residents, levels = plan.state.residents, plan.state.intermediate_levels
        self.m_known = residents is not None or levels is not None
        self.m_reached = set(levels) if levels is not None else plan.data.reached(residents or {})
        given = "residents" if levels is None else "intermediate_levels"
        self.m_source = plan.state.source_of(given) if self.m_known else ESource.PLACEHOLDER

    def has(self, level: str) -> bool:
        return not self.m_known or level in ("", "NoIntermediate") or level in self.m_reached


def _affordable(plan: SPlanInput, guid: int) -> bool:
    """Whether the player can pay the building now; true where the state does not give the money or the goods, and for
    a monument [M] (``measured`` ``monument_always_affordable``): the capture's one (50,000 credits, 80 modules) is
    usable with 26,076 credits and 64 modules."""
    credits_needed, goods = plan.data.costs(guid)
    state = plan.state
    asset = plan.data.asset(guid)
    is_monument = asset is not None and asset.get("Building/BuildingType") == "Monument"
    if is_monument and measured.value("monument_always_affordable"):
        return True
    if state.credits is not None and state.credits < credits_needed:
        return False
    return state.stock is None or all(state.stock.get(name, 0) >= tons for name, tons in goods.items())


def _is_taken_kontor(plan: SPlanInput, guid: int) -> bool:
    """[M] (``measured`` ``kontor_taken``) A harbour warehouse (``Building/BuildingType`` ``Kontor``) cannot be built
    where the player already has an island: a screenshot shows the button grey with the money and goods at hand."""
    asset = plan.data.asset(guid)
    is_kontor = asset is not None and asset.get("Building/BuildingType") == KONTOR
    return bool(plan.state.has_island) and is_kontor and measured.value("kontor_taken")


def _enabled(plan: SPlanInput, reach: _CReach, item: menudata.SMenuItem, kind: int, is_ornament: bool) -> bool:
    unlocked = reach.has(plan.data.needed_level(item.guid))
    if not unlocked and item.members and (kind >= CARD_ONLY_KINDS or is_ornament):
        unlocked = any(reach.has(plan.data.needed_level(member)) for member in item.members)
    return unlocked and _affordable(plan, item.guid)


def _drag(box: str, slot: int) -> str:
    return f"{box}/BUTTON_BOX_OFFSET/BUTTON_BOX/BUTTON_DRAG{slot}"


def _button(plan: SPlanInput, reach: _CReach, box: str, slot: int, item, kind: int, is_ornament: bool) -> list[SFill]:
    drag = _drag(box, slot)
    button = f"{drag}/BUILDMENU_BUTTON"
    note = "the entry's icon by the building's GUID"
    fills = [
        shown(drag, True, reach.m_source, GAME_RULE, "an entry whose level is reached"),
        SFill(button, "ICONGUID", item.guid, ESource.GAME_DATA, INFERRED, note),
        SFill(button, "TEMPLATE", CARD_TEMPLATE if item.members else BUTTON_TEMPLATE, ESource.GAME_DATA, GAME_RULE),
        SFill(button, "TEXT", "", ESource.STORED, INFERRED, "the stored text id has no use on a button"),
    ]
    if not _enabled(plan, reach, item, kind, is_ornament):
        fills.append(SFill(button, "STATE", "Normal+Disabled", reach.m_source, GAME_RULE, "locked or unaffordable"))
    elif _is_taken_kontor(plan, item.guid):
        why = "a harbour warehouse on an island the player holds"
        fills.append(measured_fill(button, "STATE", "Normal+Disabled", reach.m_source, "kontor_taken", why))
    elif plan.state.stock is None:
        fills.append(placeholder(button, "STATE", "the island's stock decides whether it is affordable"))
    else:  # the template stores DISABLE 1: the game enables the buttons that can be used
        fills.append(SFill(button, "DISABLE", 0, plan.state.source, INFERRED, "enabled by the menu's code"))
    return fills


def _name(plan: SPlanInput, box: str, name: int) -> list[SFill]:
    bar = f"{box}/GROUP_NAME_CONTAINER/GROUP_NAME/PANEL/LEFT"
    fills = [SFill(bar, "BACKGROUND", CUT_BAR, ESource.STORED, FILES, "the text bar's cut mode")]
    if name:
        fills.append(plan.data_text(f"{bar}/TEXT", name, "the group's name (BuildingConstructionGroup)"))
    else:
        fills.append(SFill(f"{bar}/TEXT", "TEXT", "", ESource.GAME_DATA, GAME_RULE, "this group has no name"))
        if measured.value("unnamed_group_without_bar"):  # [M] the ornament rows 2 and 3 draw neither tag nor line
            panel = f"{box}/GROUP_NAME_CONTAINER/GROUP_NAME/PANEL"
            ident = "unnamed_group_without_bar"
            fills.append(measured_fill(panel, "VISIBLE", False, ESource.GAME_DATA, ident, "no name, no bar"))
    return fills


def _group(plan: SPlanInput, reach: _CReach, number: int, group, tab: menudata.SMenuCategory) -> list[SFill]:
    box = f"GROUP_BOX{number}"
    kind, is_ornament = KINDS.index(group.key), tab.key == "Ornamental"
    entries = [item for item in group.items if reach.has(item.visible or tab.visible)][:BUTTONS_PER_ROW]
    fills = [shown(box, True, ESource.GAME_DATA, GAME_RULE, "the kind has entries"), *_name(plan, box, group.name)]
    for slot, item in enumerate(entries, 1):
        fills += _button(plan, reach, box, slot, item, kind, is_ornament)
    for slot in range(len(entries) + 1, BUTTONS_PER_ROW + 1):
        fills.append(shown(_drag(box, slot), False, reach.m_source, GAME_RULE, "no entry"))
    return fills


def _groups(plan: SPlanInput, reach: _CReach, tab: menudata.SMenuCategory) -> list[SFill]:
    groups = sorted((g for g in tab.groups if g.items and g.key in KINDS), key=lambda g: KINDS.index(g.key))[:3]
    fills: list[SFill] = []
    for number, group in enumerate(groups, 1):
        fills += _group(plan, reach, number, group, tab)
    for number in range(len(groups) + 1, 4):
        fills.append(shown(f"GROUP_BOX{number}", False, ESource.GAME_DATA, GAME_RULE, "no more groups"))
    return fills


def _factions(plan: SPlanInput, reach: _CReach, menu: menudata.SMenu2070) -> list[SFill]:
    joined = [faction.faction for faction in menu.factions if reach.has(faction.visible)]
    if len(joined) < 2:
        return [shown("PANEL_OFFSET", False, reach.m_source, GAME_RULE, "one faction: no faction row")]
    fills = []
    for faction, window in FACTION_WINDOWS:
        panel = f"{window}_PANEL"
        fills.append(shown(panel, faction in joined, reach.m_source, GAME_RULE, "a faction not joined yet"))
        fills.append(SFill(panel, "TEMPLATE", HALF if len(joined) == 2 else DEFAULT, reach.m_source, GAME_RULE))
        if faction == plan.state.faction:
            fills.append(SFill(f"{panel}/{window}_TAB", "STATE", "Checked", plan.state.source, note="shown faction"))
    return fills


def _tabs(plan: SPlanInput, reach: _CReach, faction: menudata.SMenuFaction) -> list[SFill]:
    categories = {category.key: category for category in faction.categories}
    fills = []
    for index, key in enumerate(TABS):
        label = f"BUILDMENU_TAB_LAYOUT/LABEL{index + 1}"
        category = categories.get(key)
        is_shown = (
            category is not None and reach.has(category.visible) and any(group.items for group in category.groups)
        )
        fills.append(shown(label, is_shown, reach.m_source, GAME_RULE, "its level and a group with entries"))
        if not is_shown or category is None:
            continue
        button = f"{label}/BUILDMENU_TAB_{index}"
        chosen = index == plan.state.tab
        fills.append(SFill(button, "ICONGUID", category.icon, ESource.GAME_DATA, GAME_RULE, "BuildmenuCategoryInfo"))
        fills.append(SFill(button, "ALPHA", 1.0 if chosen else 0.498, plan.state.source, GAME_RULE, "0xff or 0x7f"))
        if chosen:
            fills.append(SFill(button, "STATE", "Checked", plan.state.source, GAME_RULE, "the open tab"))
    return fills


def fill(plan: SPlanInput) -> list[SFill]:
    menu = plan.data.menu
    faction = next((f for f in menu.factions if f.faction == plan.state.faction), None) if menu else None
    if menu is None or faction is None:
        return [placeholder("BUILDMENU_GLOBAL_BOX", "VISIBLE", "the install holds no build menu data")]
    reach = _CReach(plan)
    fills = [
        shown("PRODUCTION_CHAIN_PANEL", False, ESource.STORED, GAME_RULE, "no chain card is open"),
        shown("ORNAMENTAL_BUILDING_PANEL", False, ESource.STORED, GAME_RULE, "no folder is open"),
        *_factions(plan, reach, menu),
        *_tabs(plan, reach, faction),
    ]
    keys = [category.key for category in faction.categories]
    key = TABS[plan.state.tab] if 0 <= plan.state.tab < len(TABS) else ""
    if key in keys:
        fills += _groups(plan, reach, faction.categories[keys.index(key)])
    return fills
