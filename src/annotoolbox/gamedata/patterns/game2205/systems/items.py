"""The item system of 2205's reference sheet: the fleet items and the resource packages of the meta session.

A fleet item and a package are items the whole game shares (docs/system-patterns-2205.md, "What no system covers yet").
Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "items",
        "items",
        "The fleet items and the resource packages of the meta session",
        features=(
            SSelector("FleetItem"),
            SSelector("ResourcePackage"),
            SSelector("MilitaryPointsItem"),
        ),
        kinds=("item-fleet", "item-package"),
        facts=(
            "A fleet item (FleetItem, 8) is an item that stands for a collector vehicle (Fleet/VehicleAsset): a cost"
            " in goods, repair values per product (6) and a text.",
            "The two packages are a resource package (ResourcePackage, 1: a list of goods with amounts) and the military"
            " points item (MilitaryPointsItem, 1, shown as Combat Experience).",
            "How the items are earned and spent is in the quest actions and the unlocks, not here.",
        ),
    ),
)
