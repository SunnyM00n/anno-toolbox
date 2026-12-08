"""The fill plan of the residence menu (``objectmenu_house``): the head, the need categories the level has with their
bars, the open category's need circle, and the residence's card of the info strip under it
(docs/ui/2070/object-menus-2.md, "Residence").

``fill`` is the entry, ``fill_strip`` the strip's (``objectbuttonsplan2070`` calls it for a residence).
"""

from __future__ import annotations

import math

from ...sources import needs2070
from ...sources.assetdb import SAsset, optional_int
from .. import measured
from ..values import FILES, GAME_RULE, INFERRED, ESource, SFill, measured_fill, placeholder, shown
from .planinput import SPlanInput

# category -> the text of its name, which is also its icon, as the dialog stores them on the panel [F]
CATEGORIES = {
    "FOOD": 2501000,
    "DRINK": 2501004,
    "LIFESTYLE": 2501003,
    "COMPANY": 2501001,
    "ACTIVITY": 2501002,
    "PARTICIPATION": 2501006,
    "INFORMATION": 2501005,
}
GOODS = ("FOOD", "DRINK", "LIFESTYLE")  # the others are met by buildings
BAR_PICTURE = "data/config/gui/backgrounds/prototype/objectmenu_frames/residencemenu/residence_demandpb_{}.bkg"
CIRCLE = "the need circle"
SPart = tuple[int, int, int | None, int, str]  # icon, weight, how far met, tint, the tint's measured record
PARTS = 8  # the arcs, icon buttons and separators the dialog holds
HALF = (-90.0, 90.0)  # [E] the circle is its upper half
CENTRE, ICON_SIZE = 128.0, 36.0  # [F] the arcs are 256 x 256, an icon button 36
ICON_RADIUS = CENTRE - 35.0  # [E] a part's icon stands 35 below the arc's top at the middle of the half ring
PICTURE_OF_STATE = {1: "red", 2: "yellow", 3: "green"}  # [E] the bar by the need's state; 0: no picture, empty


def _guessed_colour(plan: SPlanInput, level: str, name: str, value: int) -> str:
    """Where the state gives no need state: red where it says so, yellow below the level's quota for the category [M]
    (``measured`` ``need_bar_yellow_below_quota``), else green."""
    if name in (plan.state.red_demands or ()):
        return "red"
    quote = plan.data.needs.quotas.get(level, {}).get(name.title(), ("", 100))[1]
    is_below = 0 < value < quote and measured.value("need_bar_yellow_below_quota")
    return "yellow" if is_below else "green"


def _bar(plan: SPlanInput, level: str, name: str) -> list[SFill]:
    state = plan.state
    bar = f"{name}_DEMAND_PANEL/BUTTON/BOXLAYOUT/BUTTON_CONTENT/FULFILMENT_QUOTA"
    value = (state.demands or {}).get(name)
    if value is None:
        return [placeholder(bar, "CURRENTVALUE", "how far the need is met (state field 'demands')")]
    need = (state.demand_states or {}).get(name)
    colour = _guessed_colour(plan, level, name, value) if need is None else PICTURE_OF_STATE.get(need, "")
    if need is not None and need <= 0:
        value = 0
    picture = BAR_PICTURE.format(colour) if colour else ""
    if need is None:
        why = "red as the state says, else by the quota"
        look = measured_fill(bar, "BACKGROUND", picture, state.source, "need_bar_yellow_below_quota", why)
    else:
        look = SFill(bar, "BACKGROUND", picture, state.source, GAME_RULE, "by the need's state")
    return [SFill(bar, "CURRENTVALUE", value, state.source, FILES, "the fulfilment"), look]


def _categories(plan: SPlanInput, level: str) -> list[SFill]:
    state = plan.state
    wanted = {name.upper() for name in plan.data.needs.needed(level)}
    out: list[SFill] = []
    for name in CATEGORIES:
        panel = f"{name}_DEMAND_PANEL"
        out.append(shown(panel, name in wanted, ESource.GAME_DATA, FILES, "a level shows the needs it has"))
        if name not in wanted:
            continue
        if name == state.selected_demand:
            out.append(SFill(f"{panel}/BUTTON", "STATE", "Checked", state.source, INFERRED, "the open category"))
        out += _bar(plan, level, name)
    return out


def _selected_name(plan: SPlanInput) -> list[SFill]:
    window = "SELECTED_DEMAND_CATEGORY_NAME/PANEL/LEFT/TEXT"  # the text bar's label
    text = CATEGORIES.get(plan.state.selected_demand)
    if text is None:
        return [placeholder(window, "TEXT", f"no need category {plan.state.selected_demand!r}")]
    return [
        SFill(window, "TEXTGUID", text, plan.state.source, INFERRED, "the chosen category; food when it opens"),
        SFill("SELECTED_DEMAND_CATEGORY_ICON", "ICONGUID", text, plan.state.source, INFERRED, "its icon"),
    ]


def _tint(plan: SPlanInput, window: str, tint: int, ident: str = "") -> SFill:
    """The colour of the arc ``window``; ``ident`` names the measured record where no file gives it."""
    if ident:
        return measured_fill(window, "RGBCOLOR", tint, plan.state.source, ident, "no file holds the colour")
    return SFill(window, "RGBCOLOR", tint, plan.state.source, INFERRED, CIRCLE)


def _arc(plan: SPlanInput, edges: tuple[int, int], value: int, color: SFill) -> list[SFill]:
    """The circular bar ``color`` tints, over ``edges`` (degrees), filled from the first to ``value`` percent."""
    start, end = edges
    props = {"A1": start, "A2": start, "B1": start, "B2": end, "CURRENTVALUE": value}
    shape = [SFill(color.window, name, item, plan.state.source, INFERRED, CIRCLE) for name, item in props.items()]
    return [*shape, color]


def _filled(plan: SPlanInput, edges: tuple[int, int], value: int | None, color: SFill) -> list[SFill]:
    if value is None:
        why = "how far it is met (state field 'goods_met' or 'demands')"
        return [placeholder(color.window, "CURRENTVALUE", why)]
    return _arc(plan, edges, value, color)


def _serves(plan: SPlanInput, building: int, faction: str) -> bool:
    asset = plan.data.asset(building)
    if asset is None:
        return False
    gate = str(asset.get("BuildCost/NeedsIntermediatelevel") or "")
    return needs2070.residence_level(asset).startswith(faction) or gate == f"Intermediate{faction}"


def _parts(plan: SPlanInput, level: str) -> list[SPart]:
    """The parts (``SPart``) of the open category: the level's goods, or its faction's building."""
    name = plan.state.selected_demand
    needs = plan.data.needs
    ident = "building_need_tint"  # [M] no file holds it (a good's colour is DemandColor)
    tint: int = measured.value(ident)
    if name in GOODS:
        icons = plan.data.icons.get("ProductIconGUID", {})
        met = plan.state.goods_met or {}
        return [
            (
                icons.get(good, -1),
                weight,
                met.get(good),
                needs.colors.get(good, tint),
                "" if good in needs.colors else ident,
            )
            for good, weight in needs.goods(level, name.title())
        ]
    faction = level.rstrip("0123456789")
    served = needs.buildings.get(name.title(), [])
    building = next((guid for guid in served if _serves(plan, guid, faction)), None)
    return [] if building is None else [(building, 100, (plan.state.demands or {}).get(name), tint, ident)]


def _part(plan: SPlanInput, number: int, edges: tuple[int, int], part: SPart) -> list[SFill]:
    """Part ``number`` of the circle: the ground in the colour of what is not met, the fill over it and the icon."""
    icon, _, value, tint, ident = part
    ground = f"HOUSE_SUB_DEMAND_BG{number}"
    button = f"SUB_DEMAND_ICON_BUTTON{number}"
    fulfilment = f"{ground}/HOUSE_SUB_DEMAND_FULFILLMENT{number}"
    middle = math.radians((edges[0] + edges[1]) / 2)
    left = round(CENTRE + ICON_RADIUS * math.sin(middle) - ICON_SIZE / 2)
    top = round(CENTRE - ICON_RADIUS * math.cos(middle) - ICON_SIZE / 2)
    source = plan.state.source
    return [
        shown(ground, True, source, INFERRED, CIRCLE),
        # [M] the ground of what is not met
        *_arc(plan, edges, 100, _tint(plan, ground, measured.value("open_need_tint"), "open_need_tint")),
        *_filled(plan, edges, value, _tint(plan, fulfilment, tint, ident)),
        shown(button, True, source, INFERRED, CIRCLE),
        SFill(button, "ICONGUID", icon, source, INFERRED, "the good or building"),
        SFill(button, "LEFT", left, source, INFERRED, "at the middle of its part"),
        SFill(button, "TOP", top, source, INFERRED, "at the middle of its part"),
    ]


def part_edges(weights: list[int]) -> list[tuple[int, int]]:
    """Each part's two angles on the half ring [E]: its whole percent of the total times 1.8 degrees, the last part
    ending the ring."""
    total, start, edges = sum(weights), HALF[0], []
    for index, weight in enumerate(weights):
        end = HALF[1] if index == len(weights) - 1 else start + (weight * 100 // total) * 1.8
        edges.append((int(start), int(end)))
        start = end
    return edges


def _circle(plan: SPlanInput, level: str) -> list[SFill]:
    """The half circle: one part per good or building of the open category, as wide as its share of it."""
    parts = _parts(plan, level)[:PARTS]  # [I] in the balancing's order: how the program sorts them is not read
    if sum(part[1] for part in parts) <= 0:
        why = "the level needs nothing in the open category"
        return [placeholder("HOUSE_SUB_DEMAND_BG1", "VISIBLE", why)]
    out: list[SFill] = []
    for number, (part, edges) in enumerate(zip(parts, part_edges([part[1] for part in parts]), strict=True), 1):
        out += _part(plan, number, edges, part)
        if number < len(parts):  # the separator stands about the circle's centre: turning it puts it on the border
            out.append(shown(f"SEPARATOR{number}", True, plan.state.source, INFERRED, CIRCLE))
            out.append(SFill(f"SEPARATOR{number}", "ROTATION", edges[1], plan.state.source, INFERRED, "between parts"))
    for number in range(len(parts) + 1, PARTS + 1):
        out.append(shown(f"HOUSE_SUB_DEMAND_BG{number}", False, plan.state.source, INFERRED, CIRCLE))
        out.append(shown(f"SUB_DEMAND_ICON_BUTTON{number}", False, plan.state.source, INFERRED, CIRCLE))
    for number in range(len(parts), PARTS + 1):
        out.append(shown(f"SEPARATOR{number}", False, plan.state.source, INFERRED, CIRCLE))
    return out


def fill(plan: SPlanInput) -> list[SFill]:
    guid = plan.state.selected
    asset = plan.data.asset(guid) if guid is not None else None
    level = needs2070.residence_level(asset) if asset is not None else ""
    if guid is None or asset is None or asset.template != "ResidenceBuilding" or not level:
        return [placeholder("NAME", "TEXT", "no residence is selected (state field 'selected')")]
    material = []
    if measured.value("house_without_build_material"):  # [M] the shots show the upgrade alone
        window, ident = "HEAD_RIGHT_BOX/BUILDMATERIAL", "house_without_build_material"
        material = [measured_fill(window, "VISIBLE", False, ESource.STORED, ident, "the upgrade alone")]
    return [
        *plan.object_head(guid, "HOUSE_OBJECT_BUTTON"),
        *material,
        *_categories(plan, level),
        *_selected_name(plan),
        *_circle(plan, level),
    ]


def fill_strip(plan: SPlanInput, asset: SAsset) -> list[SFill]:
    """The info strip's ``RESIDENCE`` card: who lives in the house, the level's residents and the hit points."""
    state = plan.state
    most = optional_int(asset.get("ResidenceBuilding/MaxResidentCount"), 0)
    health = optional_int(asset.get("Hitpoints/MaxHitpoints"), 0)
    house = None
    if state.house_residents is not None and most:
        house = f"{plan.number(state.house_residents)} / {plan.number(most)}"
    level = None
    if state.level_residents is not None and state.level_capacity is not None:
        level = f"{plan.number(state.level_residents)}/{plan.number(state.level_capacity)}"
    points = plan.hit_points(health, health) if health else "-"
    card = "RESIDENCE"
    return [
        SFill("INFO_CARDS", "CARD", card, ESource.GAME_DATA, INFERRED, "the card of a residence"),
        plan.from_state(f"{card}/BUILDING_INHABITANTS/BUILDING_INHABITANTS_TEXT", house, house, "'house_residents'"),
        plan.from_state(f"{card}/LEVEL_INHABITANTS/LEVEL_INHABITANTS_TEXT", level, level, "'level_residents'"),
        SFill(f"{card}/HITPOINTS/HITPOINTS_TEXT", "TEXT", points, ESource.GAME_DATA, INFERRED, "full: no damage"),
    ]
