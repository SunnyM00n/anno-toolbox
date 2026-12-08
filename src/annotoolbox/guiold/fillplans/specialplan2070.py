"""The fill plan of the special building menu (``objectmenu_special``): the card the building has, its picture, the
number beside it and the production ring (docs/ui/2070/object-menus-1.md, "What the preview fills").

``fill`` is the entry; ``sources.specialcards2070`` says which card a building shows.
"""

from __future__ import annotations

from ...sources import specialcards2070
from .. import measured
from ..values import FILES, INFERRED, ESource, SFill, measured_fill, placeholder, shown
from .objectmenuplan2070 import head_fills
from .planinput import SPlanInput

PICTURED = ("ECO_BUILDING", "POWER_PLANT")  # cards with several pictures
COVERING = ("HOSPITAL", "FIRE_STATION", "POLICE_STATION")  # cards that show a share covered
PICTURE_NAMES = {"wind_park": "WINDPARK", "offshore_wind_park": "OFFSHORE_WINDPARK"}  # else the key in capitals [F]
ACTION_SIGN = 2600099  # the icon the dialog stores on CLEAN_UP_BUILDING [F]
OWN_CARDS = {"MONITORING_STATION": "MONITORING_STATION_SELF"}  # one's own station; the other offers to give up [I]
NUMBERS = {"electricity": "PRODUCED_ENERGY", "eco": "OZONE_VALUE"}


def _number(plan: SPlanInput, window: str, kind: str) -> SFill:
    """The number beside the ring: an effect on the eco balance carries its sign, a cover is a share."""
    output = plan.state.output
    text = None
    if output is not None:
        text = f"{plan.number(output)}%" if kind == "cover" else plan.number(output, is_signed=kind == "eco")
    return plan.from_state(window, output, text, "what the building gives")


def _card(plan: SPlanInput, key: str) -> list[SFill]:
    card = specialcards2070.CARD_BY_KEY[key]
    node = OWN_CARDS.get(card.group, card.group)
    out = [SFill("BUILDING_CARDS", "CARD", node, ESource.GAME_DATA, FILES, "the building's card")]
    if card.group in PICTURED:
        picture = PICTURE_NAMES.get(key, key.upper())
        out.append(SFill(f"{card.group}/IMAGE_CARDS", "CARD", picture, ESource.GAME_DATA, FILES, "its picture"))
    if card.value:
        out.append(_number(plan, NUMBERS[card.value], card.value))
    if card.group == "SHIELD_GENERATOR":
        out.append(_number(plan, "SHIELD_VALUE", "shield"))
    if card.group in COVERING:
        out.append(_number(plan, "DISASTER_TEXT", "cover"))
    if card.group == "OZONE_MAKER":
        out.append(shown("CLEAN_UP_BUILDING", False, ESource.STORED, INFERRED, "nothing to clean up"))
    return out


def _sign(plan: SPlanInput, group: str) -> SFill:
    """A covering building's ring holds its action [M] (the shots show the same sign as the clean up button)."""
    if group in COVERING and measured.value("covering_ring_action_sign"):
        ident = "covering_ring_action_sign"
        return measured_fill("STOPPRODUCTION", "ICONGUID", ACTION_SIGN, ESource.STORED, ident, "its action")
    return plan.pause_sign("STOPPRODUCTION")


def _ring(plan: SPlanInput, group: str) -> list[SFill]:
    """Every card has the stop button in its ring; only a building with an efficiency writes one into it."""
    efficiency = plan.state.efficiency
    has_efficiency = efficiency is not None
    out = [
        shown("STOPPRODUCTION", True, ESource.GAME_DATA, INFERRED, "every special building can be stopped"),
        shown("EFFICIENCY", has_efficiency, plan.state.source, INFERRED, "only where one is counted"),
        _sign(plan, group),
    ]
    if has_efficiency:
        out.append(
            plan.from_state("EFFICIENCY", efficiency, f"{plan.number(efficiency)}%", "[SEL_BUILDING_EFFICIENCY]")
        )
    return out


def fill(plan: SPlanInput) -> list[SFill]:
    head = head_fills(plan, "OBJECT_BUTTON")
    if head is None:
        return [placeholder("NAME", "TEXT", "no building is selected (state field 'selected')")]
    key = specialcards2070.CARD_OF.get(plan.state.selected or 0)
    if key is None:
        return [*head, placeholder("BUILDING_CARDS", "CARD", "no card is known for this building")]
    relocate = shown("RELOCATE_BUILDING", bool(plan.state.can_relocate), plan.state.source, INFERRED, "if movable")
    return [*head, *_card(plan, key), *_ring(plan, specialcards2070.CARD_BY_KEY[key].group), relocate]
