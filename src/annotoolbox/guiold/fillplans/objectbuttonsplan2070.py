"""The fill plan of the object menu's info strip (``objectmenu_buttons``): the row under a building's menu with its
maintenance, its energy, its ecology and its hit points (docs/ui/2070/object-menus-1.md).

``fill`` is the entry. The strip is a card layout: the game picks the card of the selected object's kind; a building
that makes goods shows ``DEFAULT`` [I, one screenshot of the game]. Every number comes from the asset.
"""

from __future__ import annotations

from ...sources.assetdb import SAsset, optional_int
from ..values import INFERRED, ESource, SFill, placeholder
from .planinput import SPlanInput

STRIP = "INFO_CARDS"
CARD = "DEFAULT"
ENERGY_UNIT = 4096  # the data's energy numbers: 4096 are one unit [I, a screenshot of the game shows -1 for 4096]
NO_VALUE = "-"


def _energy(asset: SAsset, plan: SPlanInput) -> str:
    units = optional_int(asset.get("MaintenanceCost/ActiveEnergyCost"), 0) / ENERGY_UNIT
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
            f"{plan.number(health)}/{plan.number(health)}" if health else NO_VALUE,
            "full hit points: the state has no damage",
        ),
    ]


def fill(plan: SPlanInput) -> list[SFill]:
    guid = plan.state.selected
    asset = plan.data.asset(guid) if guid is not None else None
    if asset is None:
        return [placeholder(STRIP, "CARD", "no building is selected (state field 'selected')")]
    out = [SFill(STRIP, "CARD", CARD, ESource.GAME_DATA, INFERRED, "the card of a building that makes goods")]
    out += [SFill(window, "TEXT", text, ESource.GAME_DATA, INFERRED, why) for window, text, why in _texts(asset, plan)]
    return out
