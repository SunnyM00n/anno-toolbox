"""The item kinds of 2205's asset sheet: crafting items, fleet items, trade route vehicles and resource packages."""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "items"

KINDS = (
    kind("item-crafting", AREA, "an item the player crafts", "CraftingItem"),
    kind("item-fleet", AREA, "an item that is a fleet", "FleetItem"),
    kind("item-trade-route-vehicle", AREA, "an item that is a trade route vehicle", "TraderouteVehicle"),
    kind(
        "item-package",
        AREA,
        "a package of resources and the military points item",
        "ResourcePackage",
        "MilitaryPointsItem",
    ),
)
