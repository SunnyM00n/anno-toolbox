"""The fertilities and lodes system of 1800's reference sheet: what an island's ground can grow and mine, and the sets
that decide which an island gets (docs/reference/asset-patterns.md, "Anno 1800").
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "fertilities-and-lodes",
        "lodes",
        "Fertilities and lodes: the goods an island's ground supports, the sets that assign fertilities and mine slots to "
        "an island, the regions' allowed lists and the buildings' needs",
        features=(
            SSelector("Fertility"),
            SSelector("FertilitySet"),
            SSelector("MineSlotSet"),
            SSelector("Region"),
        ),
        tags=(
            "WaterFertility",
            "Fertilities",
            "FertilitySet",
            "NeededFertility",
            "AddedFertility",
            "AllowedFertilities",
            "AllowedMineSlots",
            "MineSlot",
            "MineSlots",
            "MineSlotResourceSet",
            "ResourceSetCondition",
            "AllowedRegion",
            "AllowedIslandType",
            "AllowedIslandDifficulty",
            "AllowedResourceAmounts",
            "SetupFertility",
            "SetFertilityAmount",
            "SmallFertilitiesFactor",
            "HideLodesAndFertilities",
            "ActionRemoveFertility",
            "FertilityRemovalPool",
            "FertilityAsset",
            "ConditionIslandsWithFertility",
            "ConditionQuestIslandsWithFertility",
            "FertilityContext",
            "QuestFertilityContext",
            "MineSlotCountPerResourceAmount",
            "Lodes",
            "LodesInfotip",
            "LodesOrder",
            "FertilityOrder",
            "FertilityIcon",
            "FertilityText",
            "SwappableFertilityInfotip",
            "FertilitiesInfotip",
            "FactoryAddedFertilityKey",
            "Islands_FertilitiesDeposits",
        ),
        kinds=(
            "fertility",
            "world-island",
            "building-work-area",
            "building-free-area",
            "item-guildhouse",
            "buff-guildhouse",
        ),
        facts=(
            "A fertility is a thin asset (Fertility 33: an icon, a text and a WaterFertility flag on 3); a fertility set"
            " (FertilitySet 121) lists the fertilities an island of a region, type and difficulty gets, with the resource"
            " amounts it is valid for.",
            "Mines are not fertilities: a mine slot set (MineSlotSet 36) is a priority-ordered list of mine slots for an"
            " island by the same ResourceSetCondition (allowed region, island type, difficulty, resource amounts: 157"
            " set assets); a Slot asset (25) is one lode, a SlotFactoryBuilding7 (18) or a work area (12) uses it.",
            "A region names what it allows (Region 5: allowed fertilities and mine slots); the island setup scales it (a"
            " setup fertility in 11 difficulty setups, a small-fertilities factor on the AI master profile).",
            "A building needs a fertility (NeededFertility: 35 assets, 23 of them farms); a guild house item or"
            " buff adds one (AddedFertility: 46 items and 19 buffs); quests can add and remove fertilities and test islands"
            " for one.",
            "The interface: the minimap lists lodes and fertilities (order, info tips, a swappable fertility tip), the"
            " construction menu has a fertility category; a profile can hide them from its map (6 profiles).",
        ),
    ),
)
