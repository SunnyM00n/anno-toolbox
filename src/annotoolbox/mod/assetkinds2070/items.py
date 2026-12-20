"""The item and upgrade kinds of 2070's asset sheet: what an item does, by its template.

An item's template says what it does (an island upgrade, a vehicle upgrade, a used action, a quest item); the upgrades
the items and the council carry are their own kinds (docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "items"

KINDS = (
    kind(
        "item-island-upgrade",
        AREA,
        "an item that upgrades the buildings of an island",
        "IslandProductionUpgradeItem",
        "IslandEnergyProductionUpgradeItem",
        "IslandPublicBuildingsUpgradeItem",
        "IslandResidentBuildingsUpgradeItem",
        "ProductionUpgradeItem",
        "MilitaryBuildingUpgradeItem",
        "WarehouseUpgradeItem",
        "BuildCostItem",
    ),
    kind(
        "item-vehicle",
        AREA,
        "an item a ship takes: an upgrade, a shield",
        "VehicleUpgradeItem",
        "RepairVehicleUpgradeItem",
        "ShieldItem",
    ),
    kind(
        "item-stealth",
        AREA,
        "an item for stealth, detection and the searchlight",
        "StealthItem",
        "StealthDetectionItem",
        "GhostStealthItem",
        "GhostDetectionItem",
        "SearchLightItem",
    ),
    kind(
        "item-combat",
        AREA,
        "an item used in a fight",
        "HijackerItem",
        "HijackerStealFriendlyItem",
        "ExplosionItem",
        "SeaMineItem",
        "MissileDefenseItem",
        "SpawnDroneItem",
        "LetterOfMarqueItem",
        "WhiteFlagItem",
        "UseItemInArea",
    ),
    kind(
        "item-economy",
        AREA,
        "an item used for goods, licenses and plans",
        "ResourceFillItem",
        "TollItem",
        "ExpeditionItem",
        "SeedsItem",
        "CreateLicenseItem",
        "ConstructionPlanItem",
        "SeaChartItem",
    ),
    kind(
        "item-island",
        AREA,
        "an item used on an island: the black tide, the smoker, repairs, protest, the pet",
        "BlackTideCleanUp",
        "DeactivateBlackSmokerItem",
        "CleanNeutralEcoBuildingItem",
        "RepairBuilding",
        "StopProtestItem",
        "ToggleHeightItem",
        "GuidingEscortItem",
        "PetItem",
    ),
    kind("item-quest", AREA, "a quest item, a relic or junk of a ship load", "QuestItem", "TrashItem", "Relic"),
    kind("item-research", AREA, "a research item or the item formula", "ResearchDummyItem", "ItemFormula"),
    kind("item-discovery-pool", AREA, "the pool of items an expedition finds", "ItemDiscoveryPool"),
    kind("item-senate", AREA, "a council effect and a vote", "SenateEffect", "Voting"),
    kind("item-channel", AREA, "a propaganda channel: the mood or the goods", "MoraleChannel", "ResourceChannel"),
    kind(
        "upgrade-global",
        AREA,
        "a global upgrade of the player's buildings, production or unit limit",
        "BuildingUpgradeGlobal",
        "GlobalGlobalUpgrade",
        "GlobalBuildingUpgrade",
        "GlobalProductionBoostUpgrade",
        "GlobalUnitLimitUpgrade",
        "ThirdpartyTradeUpgrade",
    ),
    kind(
        "upgrade-world-patron",
        AREA,
        "the upgrade a world patron gives",
        "BuildingUpgradeWorldPatron",
        "UnitUpgradeWorldPatron",
    ),
)
