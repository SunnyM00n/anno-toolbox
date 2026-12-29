"""The harbor systems of 1800's reference sheet: the harbor warehouses, landing stages and depots with their piers, the
docklands and their modules, the shipyard and the visitor piers (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "harbors",
        "harbors",
        "Harbors: the warehouses, landing stages and depots with their loading piers, the docklands and their modules, the "
        "shipyard, the visitor piers, the harbor office and the scenes",
        features=(
            SSelector("HarborWarehouse7"),
            SSelector("HarborWarehouseSlot7"),
            SSelector("HarborWarehouseStrategic"),
            SSelector("HarborLandingStage7"),
            SSelector("HarborLandingStage7_BuildPermit"),
            SSelector("HarborDepot"),
            SSelector("HarborOffice"),
            SSelector("Warehouse"),
            SSelector("DocklandMain"),
            SSelector("DocklandModule"),
            SSelector("DocklandModuleRepair"),
            SSelector("DocklandPierModule"),
            SSelector("DocklandStorageModule"),
            SSelector("DocklandItemModule"),
            SSelector("Shipyard"),
            SSelector("VisitorPier"),
            SSelector("VisitorPierColony"),
            SSelector("KontorFeature"),
        ),
        ui_features=(
            SSelector("ObjectmenuPierScene"),
            SSelector("ObjectmenuKontor"),
            SSelector("ObjectmenuShipYardScene"),
            SSelector("ObjectMenuShipYardConsoleScene"),
            SSelector("DocklandsScene"),
            SSelector("ObjectmenuVisitorHarborScene"),
        ),
        tags=(
            "LoadingPier",
            "NumOfPiers",
            "LoadingSpeed",
            "MinLoadingTime",
            "AllowExclusiveTrading",
            "StorageBase",
            "Warehouse",
            "WarehouseStorage",
            "DistributionCenter",
            "KontorType",
            "KontorUpgrades",
            "Dockland",
            "AdditionalModuleLimitsPerExportLevel",
            "TradeContractSlotsForMainBuilding",
            "LoadingSpeedBoostPerModule",
            "DocklandModuleExport",
            "DocklandModuleItem",
            "DocklandModulePier",
            "DocklandModuleRepair",
            "DocklandModuleSpeed",
            "DocklandModuleStorage",
            "Shipyard",
            "AssemblyOptions",
            "AssemblyFilter",
            "ShipyardAddAssemblyOptions",
            "ShipyardReplaceAssemblyOptions",
            "VisitorHarbor",
            "ActivatesBusStops",
            "RepairCrane",
            "BuildingModule",
            "ModuleOwner",
            "KontorUpgrade",
            "PierUpgrade",
            "PierSpeedUpgrade",
            "ShipyardUpgrade",
            "KontorBuildDistance",
            "KontorSwitchCosts",
            "BlockAirshipHangar",
            "ConditionIsDocklandsExportPyramidFull",
            "DocklandsExportContract",
        ),
        kinds=("building-harbor", "building-dockland", "building-institution", "building-module", "unit-vehicle"),
        facts=(
            "A harbor building loads ships through a LoadingPier block (the number of piers, the loading speed, the shortest"
            " stay, whether trading can be exclusive) on a warehouse: the harbor warehouse (HarborWarehouse7, 50, with"
            " its slot variant), the strategic one (13, the freight station of the railway), the landing stage (4 and its permit"
            " variant) and the depot (9, storage only); a harbor office (3) and the guild house are warehouses too, with a"
            " distribution center (the kontor type and its upgrades).",
            "The docklands (DocklandMain, 1) are a harbor with modules: the main building holds the module limits per export"
            " level, the trade contract slots and the loading speed boost per speed module; five module assets (export, item,"
            " pier, repair, storage) are built onto it (BuildingModule, ModuleOwner), each with the block of its job.",
            "The shipyard (3, and the monuments that carry one: 12) builds ships from an assembly option list that a filter and"
            " the harbor office items change (ShipyardUpgrade, ShipyardAddAssemblyOptions); the repair crane is a module.",
            "Visitors: VisitorPier (2, and the colony variant) spawns the tourists and starts the bus network"
            " (ActivatesBusStops); the harbor office's kontor upgrades and the pier speed upgrade (PierUpgrade, 147) are the"
            " items' links to the piers.",
            "The interface: the pier, kontor and shipyard object menus (and the shipyard's console scene), the docklands scene.",
        ),
    ),
)
