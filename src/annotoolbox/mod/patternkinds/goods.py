"""The goods kinds of the asset reference sheet: goods, needs, production chains, population levels and items.

117's assets are picked by template and name. Findings in docs/reference/asset-patterns.md "Goods and items".
"""

from __future__ import annotations

from ..patternkind117 import SKind, SSelector

AREA = "goods"

KINDS = (
    SKind(
        "goods-product",
        AREA,
        "a good that is made, stored and traded (117's 'Good ...' products; money and permits are left out)",
        (SSelector("Product", "^Good "),),
    ),
    SKind(
        "goods-need",
        AREA,
        "a need of a population level: a good or a public service it wants",
        (SSelector("Need", "^Need Roman "),),
    ),
    SKind(
        "goods-chain",
        AREA,
        "a production chain: the buildings and goods one end product needs",
        (SSelector("ProductionChain", "^Production Chain Roman "),),
    ),
    SKind(
        "goods-population-level",
        AREA,
        "a population level: its needs, homes and unlock rules",
        (SSelector("PopulationLevel"),),
    ),
    SKind(
        "goods-population-group",
        AREA,
        "a population group: the levels one people grows through",
        (SSelector("PopulationGroup7"),),
    ),
    SKind(
        "item-effect",
        AREA,
        "an item with an effect: the specialists and captains",
        (SSelector("Item", "^(Specialist|Captain) "),),
    ),
    SKind(
        "item-target-pool",
        AREA,
        "a pool of buildings or units that an item's effect targets as one",
        (SSelector("AssetPool", "^Asset Pool (All|Roman|Production) "),),
    ),
    SKind(
        "item-ui",
        AREA,
        "an item with its own action panel: the letters and resource packs",
        (SSelector("ItemWithUI"),),
    ),
    SKind(
        "item-quest",
        AREA,
        "a quest item: found, carried and handed in",
        (SSelector("ItemQuest"),),
    ),
)
