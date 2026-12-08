"""The fill plan of the object menu's info strip (``objectmenu_buttons``): the row under a building's menu with its
maintenance, its energy, its ecology and its hit points (docs/ui/2070/object-menus-1.md).

``fill`` is the entry. The strip is a card layout: the game picks the card of the selected object's kind; a building
that makes goods shows ``DEFAULT`` [M, one screenshot of the game] and its numbers come from the asset. A residence's
card is ``houseplan2070.fill_strip``; a ship's, a harbour's or a wreck's card is named by the state.
"""

from __future__ import annotations

from ...formats import isd2070
from ...sources.assetdb import SAsset, optional_int
from .. import measured
from ..values import INFERRED, ESource, SFill, measured_fill, placeholder
from . import houseplan2070
from .planinput import SPlanInput

STRIP = "INFO_CARDS"
CARD = "DEFAULT"
NO_VALUE = "-"
ENDLESS = "∞"  # hit points of what cannot be destroyed
# the cards of objects that are not the player's buildings and what each writes [I]
NAMED_CARDS = {
    "OTHER": ("ECOCOST", "HITPOINTS"),
    "SHIP": ("MAINTENANCE", "ATTACK_POWER", "HITPOINTS"),
    "OTHER_VEHICLES": ("ATTACK_POWER", "HITPOINTS"),
    "RESOURCE": ("HITPOINTS",),
}


def _energy(asset: SAsset, plan: SPlanInput) -> str:
    # [I] the energy fields share the format's fixed point (4096): documented for positions, not read for these
    units = optional_int(asset.get("MaintenanceCost/ActiveEnergyCost"), 0) / isd2070.FIXED
    return NO_VALUE if not units else f"-{plan.number(round(units))}"


def _texts(asset: SAsset, plan: SPlanInput) -> list[tuple[str, str, str]]:
    """(window, text, why) of the numbers the strip shows for ``asset``."""
    upkeep = optional_int(asset.get("MaintenanceCost/ActiveCost"), 0)
    health = optional_int(asset.get("Hitpoints/MaxHitpoints"), 0)
    return [
        (f"{CARD}/MAINTENANCE/MAINTENANCE_TEXT", f"-{plan.number(upkeep)}" if upkeep else NO_VALUE, "the running cost"),
        (f"{CARD}/ENERGY/ENERGY_TEXT", _energy(asset, plan), "the energy the building needs"),
        (f"{CARD}/ECOCOST/ECOCOST_TEXT", NO_VALUE, "no field of the asset gives an ecology value"),
        (
            f"{CARD}/HITPOINTS/HITPOINTS_TEXT",
            plan.hit_points(health, health) if health else NO_VALUE,
            "full hit points: the state has no damage",
        ),
    ]


def _named_card(plan: SPlanInput, card: str) -> list[SFill]:
    """A card the state names, with the strip's numbers."""
    if card not in NAMED_CARDS:
        return [placeholder(STRIP, "CARD", f"no card {card!r} (state field 'strip_card')")]
    strip = plan.state.strip or {}
    points, most = strip.get("hitpoints"), strip.get("max_hitpoints")
    health = ENDLESS if points == -1 else None if points is None or most is None else plan.hit_points(points, most)
    upkeep = strip.get("maintenance")
    texts = {
        "ECOCOST": NO_VALUE,
        "MAINTENANCE": None if upkeep is None else plan.number(upkeep),
        "ATTACK_POWER": plan.state.strip_attack or None,
        "HITPOINTS": health,
    }
    out = [SFill(STRIP, "CARD", card, plan.state.source, INFERRED, "the card of the object's kind")]
    for slot in NAMED_CARDS[card]:
        out.append(plan.from_state(f"{card}/{slot}/{slot}_TEXT", texts[slot], texts[slot], "state 'strip'"))
    return out


def fill(plan: SPlanInput) -> list[SFill]:
    if plan.state.strip_card:
        return _named_card(plan, plan.state.strip_card)
    guid = plan.state.selected
    asset = plan.data.asset(guid) if guid is not None else None
    if asset is None:
        return [placeholder(STRIP, "CARD", "no building is selected (state field 'selected')")]
    if asset.template == "ResidenceBuilding":
        return houseplan2070.fill_strip(plan, asset)
    out = []
    if measured.value("producer_strip_card"):  # [M]
        out = [measured_fill(STRIP, "CARD", CARD, ESource.GAME_DATA, "producer_strip_card", "a producer's card")]
    return out + [
        SFill(window, "TEXT", text, ESource.GAME_DATA, INFERRED, why) for window, text, why in _texts(asset, plan)
    ]
