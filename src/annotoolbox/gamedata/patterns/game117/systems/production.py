"""The production and the storage-and-logistics systems of the reference sheet: the factories, their chains, fertility
and free areas, and the warehouses, transporters and distribution that move the goods (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "production",
        "production",
        "Production: the factory buildings of every template, the chains that group them, the goods, the fertility and "
        "free areas they work on and the buffs that change their cycle",
        features=(
            SSelector("ProductionChain"),
            SSelector("Production"),
            SSelector("Production Field"),
            SSelector("SlotFactoryBuilding7"),
            SSelector("Production Area"),
            SSelector("Production Marsh"),
            SSelector("Production Marsh Area"),
            SSelector("Production Marsh Pasture"),
            SSelector("ProductionEmbankment"),
            SSelector("ProductionEmbankmentArea"),
            SSelector("ProductionEmbankmentModuleOwner"),
            SSelector("ProductionModuleSilo"),
            SSelector("Product"),
            SSelector("Fertility"),
            SSelector("FertilityPool"),
            SSelector("FertilitySet"),
        ),
        ui_features=(SSelector("ObjectmenuProductionScene"), SSelector("OnScreenAreaProductivityScene")),
        tags=(
            "Factory7",
            "FactoryBase",
            "FactoryInputs",
            "FactoryOutputs",
            "CycleTime",
            "IsMainFactory",
            "MaxTransporterRange",
            "StorageAmount",
            "NeedsFuelInput",
            "ModuleOwner",
            "FreeAreaProductivity",
            "FreeAreaType",
            "NeededArea",
            "NeededFertility",
            "NeedsSlot",
            "ProductivityBuff",
            "EmbankmentReplacement",
            "FactoryUpgrade",
            "ProductivityUpgrade",
            "AdditionalOutputCycle",
            "AddedFertility",
            "AddedAreaFertility",
            "FertilityPercent",
            "ForceProductSameAsFactoryOutput",
            "ProductionChain",
            "IsWorkforce",
            "ConditionFactoryProductivity",
            "ConditionProductivity",
        ),
        lua=(r"Factory", r"Production", r"(?<!Religion)Productivity", r"FreeArea", r"CProduct(Asset|Amount)"),
        kinds=(
            "goods-chain",
            "goods-product",
            "building-production",
            "building-farm",
            "building-field",
            "building-slot-factory",
            "building-work-area",
            "world-fertility",
            "world-fertility-set",
        ),
        facts=(
            "A factory is a building asset whose Factory7 and FactoryBase blocks hold the recipe: FactoryInputs and"
            " FactoryOutputs (items of a product, an amount and a storage amount), the cycle time, the maximum"
            " transporter range and whether it is the main factory of its chain; the template chooses how it gets its"
            " land: Production (the plain factory; 6 name a fertility), Production Field (a module owner), SlotFactoryBuilding7"
            " (a fertility, 17 name one), Production Area (a free area), the marsh and embankment variants.",
            "A product (Product, 195) is the good: IsWorkforce marks the 14 that are workforce and StorageLevel says"
            " whether it is stored at a building or an area; a ProductionChain asset (138) names one chain of the"
            " build menu and the chain panel.",
            "Land is fertility: a slot factory needs a fertility (NeededFertility) of a FertilitySet or FertilityPool"
            " the island carries; a free-area factory (FreeAreaProductivity) works on the area around it.",
            "Buffs change the factory through one block (FactoryUpgrade: ProductivityUpgrade on 234 assets,"
            " AdditionalOutput with its cycle, AddedFertility, FertilityPercent); an area buff adds fertility"
            " (AddedAreaFertility, AreaFertilityPercent).",
            "The factory panel is two scene assets (ObjectmenuProductionScene, OnScreenAreaProductivityScene) over the"
            " Lua classes of the factory property, the free-area productivity and the object menu's production data.",
            "Storage and transport of the goods are the storage-logistics system; a factory's LogisticNode is the"
            " handle between the two.",
        ),
    ),
    SSystem(
        "storage-logistics",
        "production",
        "Storage and logistics: the warehouses and harbour warehouses, the logistic node every goods building carries, "
        "the transporters, the distribution, the overflow storage and the storage panel",
        features=(
            SSelector("Warehouse"),
            SSelector("HarborWarehouse"),
            SSelector("HarborWarehouseSlot7"),
            SSelector("WarehouseEmbankment"),
            SSelector("Warehouse_Marsh"),
            SSelector("HarborDepot"),
            SSelector("Transporter"),
            SSelector("WarehouseBuff"),
            SSelector("ProductStorageList"),
            SSelector("UiConfigStorage"),
            SSelector("UiConfigStorageSearch"),
        ),
        ui_features=(SSelector("OnScreenTransporterInfoScene"), SSelector("ObjectmenuKontor")),
        tags=(
            "LogisticNode",
            "StorageBase",
            "CanStoreAllNormalProducts",
            "Warehouse",
            "WarehouseStorage",
            "StorageMax",
            "StorageCapacityModifier",
            "ProductStorageList",
            "OverflowStorageList",
            "IsStorageConsideredOverflowStorage",
            "OverflowStorageRiskMultiplier",
            "OverflowStorageRiskMultiplierUpgrade",
            "Distribution",
            "DistributionUpgrade",
            "WarehouseUpgrade",
            "Transporter7",
            "TransporterCountMax",
            "MaxTransporterRange",
            "StorageAmount",
            "StorageLevel",
            "LoadingPier",
            "PierUpgrade",
            "ConditionInStorage",
            "InStorageGoods",
            "ConditionProductCapacityReached",
        ),
        lua=(r"Storage", r"Warehouse", r"Logistic", r"Transporter", r"Distribution", r"Kontor"),
        kinds=("building-warehouse", "building-harbor-yard", "building-kontor"),
        facts=(
            "A warehouse is a building asset with a Warehouse block (the storage maximum per good) and a StorageBase"
            " block (which goods it takes); the harbour warehouses (HarborWarehouse) add a loading pier and a"
            " Distribution block of deltas; the overflow warehouses are marked (IsStorageConsideredOverflowStorage,"
            " OverflowStorageRiskMultiplier).",
            "Every building that stores or moves goods carries a LogisticNode, found on factories, institutions,"
            " residences and warehouses alike; a factory's own storage is its StorageAmount per product and the range"
            " its transporters reach is MaxTransporterRange.",
            "A transporter is an asset of the Transporter template (2, a Transporter7 block); a building's transporter"
            " limit is TransporterCountMax in its LogisticNode (37 assets).",
            "Buffs change the system through WarehouseUpgrade (the capacity modifier, the overflow risk) and"
            " DistributionUpgrade on building buffs; the one WarehouseBuff asset is a pier and warehouse buff.",
            "Quests read the stock through ConditionInStorage (InStorageGoods, a compare operator) and the capacity"
            " through ConditionProductCapacityReached.",
            "The storage panel is the Kontor's object menu scene and the transporter overlay scene over the Lua classes"
            " of the kontor and warehouse panel data and the logistic node and warehouse properties.",
        ),
    ),
)
