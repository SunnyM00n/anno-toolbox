"""The water systems of 1800's reference sheet: irrigation (pumps, canals, fertilizer, the fields that need water) and
the Africa water supply. (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "irrigation",
        "water",
        "Irrigation: the feature, the sources and the fertilizer base, the pipes, the farms and fields that need water, "
        "the buffs, the quests that count it and the water a city building needs",
        features=(
            SSelector("IrrigationFeature"),
            SSelector("IrrigationPropagationSource"),
            SSelector("IrrigationPropagationSourceNoSlot"),
            SSelector("FertilizerBaseBuilding"),
            SSelector("FertilizerBaseModule"),
        ),
        ui_features=(),
        tags=(
            "IrrigationSource",
            "AutoWaterBaseTile",
            "PipeFillCapacity",
            "TooManyPipesInfolayerIcon",
            "CanBeFilledDynamically",
            "MaxDynamicFillCapacity",
            "IrrigationUpgrade",
            "PipeCapacityUpgrade",
            "MaxDynamicFillCapacityUpgrade",
            "ModuleIrrigation",
            "RequiresIrrigation",
            "BoostedByIrrigation",
            "IrrigationLevelsWorking",
            "IrrigationLevelsBoosting",
            "EnableIrrigationFertilizer",
            "FertilizerModuleData",
            "AmountNonIrrigatedModulesRequiredForInfolayer",
            "MissingIrrigationInfolayerIcon",
            "IsIrrigationPipe",
            "IrrigationPipe",
            "IrrigationConfig",
            "IrrigationSpreadOverride",
            "IrrigationTiles",
            "IrrigationIslandSeeds",
            "StaticIrrigationRandomizerFrequency",
            "WaterFertility",
            "ConditionIrrigatedModules",
            "ConditionIrrigationCapacityExceeded",
            "ActionUnlockIrrigationTypeForIsland",
            "IrrigatedTiles",
            "RatingNotIrrigatedTiles",
            "ObjectWatered",
            "Watered",
            "RequiresWater",
            "MissingWaterInfolayer",
        ),
        kinds=("building-irrigation", "building-field", "building-farm", "feature-infrastructure", "fertility"),
        facts=(
            "Water enters at a source: IrrigationPropagationSource (a pump on a river, with a slot),"
            " IrrigationPropagationSourceNoSlot (a basin, which can be filled dynamically by events) and the fertilizer"
            " base building and module (a well and a furrow); each carries an IrrigationSource block (the fertilizer type,"
            " the tile it spreads, how many pipes it can fill).",
            "The pipes are streets: a Street with IsIrrigationPipe (four); the"
            " IrrigationFeature asset holds the spreading rule, the tile definitions (how far a source spreads, whether the"
            " tile itself is irrigated), the fill and dry-out effects, the island seeds and the static randomizer.",
            "A field takes part through ModuleIrrigation: RequiresIrrigation (9 fields) or BoostedByIrrigation (pastures);"
            " a farm lists how many irrigation levels let it work or boost it (IrrigationLevelsWorking,"
            " IrrigationLevelsBoosting, EnableIrrigationFertilizer) and its fertilizer module data (FertilizerModuleData).",
            "Seasons change the spread (IrrigationSpreadOverride, 14 season assets); items and buffs change the capacity"
            " (IrrigationUpgrade: PipeCapacityUpgrade, MaxDynamicFillCapacityUpgrade).",
            "Quests count it (ConditionIrrigatedModules, ConditionIrrigationCapacityExceeded,"
            " ActionUnlockIrrigationTypeForIsland); the player counters hold the irrigated tiles and the watered objects;"
            " the placement score rates the tiles that are not irrigated.",
            "A second, smaller water need exists: Watered (RequiresWater, one asset, the Africa city institution) with its"
            " own warning icon.",
        ),
    ),
)
