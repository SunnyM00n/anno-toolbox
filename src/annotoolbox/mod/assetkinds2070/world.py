"""The world kinds of 2070's asset sheet: the objects of an island and of the map.

Objects and nature on an island, the deposits, the explorable places and the stations a quest guides to
(docs/reference/asset-patterns.md, "Anno 2070"). The islands and map templates are files, not assets.
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "world"

KINDS = (
    kind(
        "world-object",
        AREA,
        "an object with no rules: a prop, a selectable, a hitpoint holder",
        "SimpleObject",
        "SimpleSelectable",
        "SimpleHitpoints",
    ),
    kind(
        "world-nature",
        AREA,
        "vegetation, a tree, a mountain or a stone",
        "Vegetation",
        "Tree",
        "NatureMountainObject",
        "SimpleStoneObject",
    ),
    kind("world-resource", AREA, "a deposit or a river", "Resource", "ResourceRiver", "ResourceWithBoids"),
    kind("world-explorable", AREA, "an explorable place or a path of a mine", "ExplorableObject", "MinePathObject"),
    kind(
        "world-escort-station",
        AREA,
        "a station a guiding escort leads to",
        "GuidingEscortStation",
        "GuidingEscortStationUnderWater",
    ),
    kind("world-introduction", AREA, "an introduction of a session", "Introduction"),
    kind(
        "world-balancing",
        AREA,
        "the balancing asset, the name pools and the category pool",
        "Balancing",
        "NamePool",
        "QuestCSP",
        "AssetCategoryPool",
    ),
)
