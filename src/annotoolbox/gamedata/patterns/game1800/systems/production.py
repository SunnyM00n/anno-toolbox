"""The production and logistics systems the games share: the factories, farms and recipes, the goods and the
production chains, the warehouses and the transporters (docs/system-patterns-1800.md, "The shared systems").
Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "production",
        "production",
        "Production: the factories and farms, the recipes, the goods and the production chains, the modules and the"
        " productivity upgrades",
        features=(
            SSelector("FactoryBuilding7"),
            SSelector("Multifactory"),
            SSelector("FarmBuilding"),
            SSelector("Farmfield"),
            SSelector("SlotFactoryBuilding7"),
            SSelector("HeavyFactoryBuilding"),
            SSelector("RecipeFarm"),
            SSelector("FreeAreaRecipeBuilding"),
            SSelector("Recipe"),
            SSelector("RecipeList"),
            SSelector("ProductionChain"),
            SSelector("Product"),
            SSelector("ProductList"),
            SSelector("ProductFilter"),
        ),
        ui_features=(SSelector("ObjectmenuProductionScene"),),
        tags=(
            "FactoryBase",
            "Factory7",
            "FactoryInputs",
            "FactoryOutputs",
            "FactoryUpgrade",
            "ProductivityUpgrade",
            "ModuleOwner",
            "ModuleLimits",
            "RecipeBuilding",
            "FreeAreaProductivity",
            "NeededFertility",
            "ModuleIrrigation",
        ),
        kinds=("building-factory", "building-farm", "building-field", "building-free-area", "good-product", "recipe"),
        facts=(
            "A factory (FactoryBuilding7 and its variants, Multifactory, SlotFactoryBuilding7, HeavyFactoryBuilding) and a"
            " farm (FarmBuilding with its Farmfield) carry the Factory7 and FactoryBase blocks with inputs and outputs;"
            " modules and upgrades change them (FactoryUpgrade, ProductivityUpgrade, ModuleOwner, ModuleLimits).",
            "The recipe is an asset of its own in 1800 (Recipe, RecipeFarm, RecipeList); a building that has several asks"
            " for them through RecipeBuilding. A chain (ProductionChain) lists the goods in order, a good is a Product.",
            "A farm needs a fertility on its island (NeededFertility) and may need irrigation (ModuleIrrigation).",
        ),
    ),
    SSystem(
        "storage-logistics",
        "logistics",
        "Storage and logistics: the warehouses and depots, the transporters and what a node stores",
        features=(
            SSelector("Warehouse"),
            SSelector("HarborWarehouse7"),
            SSelector("HarborWarehouseStrategic"),
            SSelector("HarborDepot"),
            SSelector("Transporter"),
            SSelector("ProductStorageList"),
            SSelector("IslandStorage"),
            SSelector("ItemTransferFeature"),
            SSelector("SessionTransferFeature"),
        ),
        tags=(
            "LogisticNode",
            "StorageAmount",
            "StorageBase",
            "WarehouseUpgrade",
            "DistributionUpgrade",
            "TransporterCountMax",
            "Distribution",
            "DistributionCenter",
        ),
        kinds=("building-harbor", "unit-vehicle"),
        facts=(
            "Goods move through logistic nodes (LogisticNode) that store an amount per good (StorageAmount, StorageBase);"
            " the warehouses of the harbor (HarborWarehouse7 and its strategic variant) are shared with the harbors system.",
            "Upgrades widen a warehouse or its distribution (WarehouseUpgrade, DistributionUpgrade) and a transporter's"
            " count is capped (TransporterCountMax).",
        ),
    ),
)
