"""The population and needs system in 2205's reference sheet: the levels and groups of residents, their homes, their needs
and what they pay. Nothing here was run in the game (docs/reference/asset-patterns.md, "Anno 2205")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "population-needs",
        "population",
        "Population and needs: the levels and groups of residents, the homes, the basic and the consumption needs, "
        "the satisfaction levels and what the residents give",
        features=(
            SSelector("PopulationLevel"),
            SSelector("PopulationGroup"),
            SSelector("ResidenceBuilding"),
            SSelector("BasicNeed"),
            SSelector("NeedCategory"),
        ),
        ui_features=(SSelector("ObjectmenuResidenceFrame"), SSelector("InfoTip", "Resident|Population|Need")),
        tags=(
            "Residence",
            "ResidentBuildingType",
            "Upgradable",
            "NextGUID",
            "UpgradeCost",
            "BuildingPopulationMin",
            "BuildingPopulationMax",
            "EstatePopulationMax",
            "BasicNeeds",
            "ConsumptionNeeds",
            "SatisfactionValue",
            "PopulationLevelLink",
            "SatisfactionLevels",
            "ChangeModifier",
            "UpgradeMinSatisfaction",
            "NeedList",
            "NeedType",
            "InfolayerWarning",
            "PublicNeeds",
            "ProfileLink",
            "NeedGroupIcon",
            "LevelUpMessage",
            "PopulationUpgrade",
            "ResidenceInfos",
            "=PopulationByLevel",
            "=PopulationLevel",
        ),
        movies=(r"ObjectMenuResidence",),
        kinds=("goods-population-level", "goods-population-group", "goods-need", "building-residence"),
        facts=(
            "A population level (PopulationLevel, 12) is one tier of residents of a region: how many live in a building and"
            " in an estate (BuildingPopulationMax, EstatePopulationMax), what it needs, what it gives and how it feels.",
            "A level lists its needs twice: BasicNeeds (items that name a BasicNeed asset, the public services and the"
            " logistic coverage) and ConsumptionNeeds (items that name a Goods asset), each with an amount per resident and"
            " a satisfaction value, and a link back to the level.",
            "A level's Outputs are the residents' contribution: Credits (the taxes) and Workforce per supply level"
            " (ValidForDifficultyWorkforce); ChangeModifier is how fast the population follows its target.",
            "Five satisfaction levels (SatisfactionLevels: Angry, Unhappy, Content, Happy, Euphoric) each carry the"
            " resident's feedback text, a portrait sequence, a mood icon and two audio messages; a ProfileLink names the"
            " portrait profile that speaks.",
            "A level carries a Trigger and the Locked block (the first level's trigger is ConditionAlwaysTrue).",
            "A group (PopulationGroup, 5) lists the levels of one region and for each the buildings the build menu shows"
            " (Buildings, BuildingsBottom) and the workforce it makes.",
            "A home (ResidenceBuilding, 18) names its level (Residence/PopulationLevel) and its next tier"
            " (Upgradable/NextGUID with the upgrade cost in goods).",
            "A need category (NeedCategory, 4) lists the needs in a group for the panel; a BasicNeed (13) names its type"
            " (BasicNeed1 to 4, Energy), the info-layer warning it raises and a sorting order.",
            "The effects of research and dominance change the population through PopulationUpgrade; quests and triggers read"
            " it through the player counters (PopulationByLevel).",
        ),
    ),
)
