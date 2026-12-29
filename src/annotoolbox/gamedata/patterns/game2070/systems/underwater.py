"""The underwater system of 2070's reference sheet: the layer, the plateaus' buildings, the submarines and the resources.

2070 has no asset for "the underwater layer": it is a world layer and an island clime (datasets), a swap between a
building and its underwater twin (``SwapUnderwaterGUID``), a dive base for the submarines (``BuildUnderwaterGUID``), the
camera's submerged values and the add-on's balancing of resources and black smokers. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "underwater",
        "underwater",
        "Underwater: the world layer and clime, the underwater twins of the warehouse, the streets and the energy"
        " transmitter, the submarines that dive and found them, the underwater production buildings and resources,"
        " the black smokers and the camera's submerged values",
        features=(
            SSelector("Submarine"),
            SSelector("SubmarineWarship"),
            SSelector("ScannerSubmarine"),
            SSelector("WarehouseWithGuns", "^(warehouse|underwater (warehouse[23]?|markethouse))$"),
            SSelector("Markethouse", "^markethouse$"),
            SSelector("Street", "^(Street_|Tech-Highway$|UnderwaterBuildingConnectors$)"),
            SSelector("SimpleProductionBuilding", "^(underwater_)?energy_transmitter$"),
            SSelector("SimpleTransporter", "^(UnderwaterTransporter|underwater_transportation_drone)$"),
            SSelector("SimpleFlyingUnit", "^black_smoker_collector$"),
            SSelector(
                "FarmBuilding",
                "^(rubble_recycler|algae_farm|recycling_station|manganese_miner|diamond_harvesting_station"
                "|black_smoker_miner[a-z_]*|electronic_recycler|geothermical_powerplant)$",
            ),
            SSelector("FarmfieldObject", "^(rubble_recycler_field|algaefarm_field|diamond_harvesting_field)$"),
            SSelector("FactoryBuilding", "^manganese_harvesting_station$"),
            SSelector("LinkedObjectProductionBuilding", "^sea_current_turbine$"),
            SSelector("MilitaryBuilding", "^underwater_defence_battery$"),
            SSelector("ThirdPartyBuilding", "^geothermical_powerplant$"),
            SSelector("ResourceRiver", "^geothermical_base$"),
            SSelector("Resource", "^underwater_oil_field$"),
            SSelector("NatureMountainObject", "^underwater_(cliff|rockbridge|reef)$"),
            SSelector("SimpleObject", "^underwater_(smoke|warehouse_probe)$"),
            SSelector("SimpleBuilding", "^underwater_reef_campaign$"),
            SSelector("SimpleBlocking", "^thirdparty_placementcheckunderwater$"),
            SSelector("Ambient", "^ambient_(underwater|oilrig_underwater)$"),
            SSelector("SeaMine", "^SeaMineUnderwater$"),
            SSelector("UnderwaterBomb"),
            SSelector("DeactivateBlackSmokerItem"),
            SSelector("FlotsamQuestUnderwater"),
            SSelector("GuidingEscortStationUnderWater"),
            SSelector("MapQuestUnderWater"),
            SSelector("PuzzlePictureQuestUnderwater_Diver"),
            SSelector("PuzzlePictureQuestUnderwater_Wale"),
            SSelector("SmuggleQuestObjectUnderwater"),
            SSelector("SubmarineAccidentQuest"),
            SSelector("TradingRaceQuestUnderWater"),
            SSelector("TradingRaceQuestUnderWaterOpponent"),
            SSelector("UnderWaterQuestRoamerUnit"),
            SSelector(
                "DefaultValues",
                "^game:(Ship/BuildUnderwaterGUID|Blocking/SwapUnderwaterGUID|TradePartner/AllowedWorldLayer"
                "|AmbientSound/CameraLayer|Balancing/(MinUnderwaterIslandLength|Movement|WorldSettings)"
                "|GUIBalancing/(CameraHeightSubmerged|CameraDistSubmerged|CameraSubmergeFocus|CameraSubmergeJump"
                "|MinimapUnderwater[A-Za-z]+))$",
            ),
            SSelector(
                "DefaultValues",
                "^(features:(SeaMine/UnderwaterSeaMineObject|Seed/GeneratedFertilityClime)"
                "|ai:UnitManager/UnitGoalPriorities|questconfig:Balancing/PlayerCounterNames)$",
            ),
            SSelector(
                "DataSetItem",
                "^(Clime|IslandType/Underwater|WorldLayer|CameraLayer|ResourceKind/Underwater[A-Za-z]+)(/|$)"
                "|^BlockingType/UnderwaterBuilding$|^BuildableType/(NeedsUnderwater|NotUnderwater)$"
                "|^ObjectCondition/CanDive$|^WalkingType/Submarine$|^UnitGoal/(DiveUp|DiveDown|ColonizeUnderWaterIsland)$"
                "|^AIUnitCommand/Dive|^PlayerCounter/(.*Underwater.*|.*Submarine.*|CameraTimeUnderwater.*)$"
                "|^PlayerAction/UsedUnderWaterCamera$|^QuestFlag/EnableUnderwaterCamera$"
                "|^QuestCondition/UnderwaterCameraActive$|^NewsMessage/DiscoverUnderwater$|^NamePools/UnderWater$"
                "|^InfoLayerType/Underwater[A-Za-z]+$|^AnimalLayer/DeepSeaLayer$|^RecordsetType/Underwater$"
                "|^PuzzlePictureSpawnPosition/UnderWater$|^GameAction/UnderwaterBombs$",
            ),
        ),
        tags=(
            "SwapUnderwaterGUID",
            "BuildUnderwaterGUID",
            "StartSubmerged",
            "FlyVerticalSpeed",
            "WalkingType",
            "AllowedWorldLayer",
            "UnderwaterExpedition",
            "UnderwaterSeaMineObject",
            "GeneratedFertilityClime",
            "CSLMainIslandUnderwaterModul",
            "ShipSpawnLayers",
            "DistanceToLand",
            "MinUnderwaterIslandLength",
            "SubmarineIslandBlockerRadius",
            "EnableGhostDepthSub",
            "EnableGhostDepthWater",
            "DefaultWaterDepth",
            "CameraHeightSubmerged",
            "CameraDistSubmerged",
            "BlackSmoker",
            "MinBlackSmokerTime",
            "MaxBlackSmokerTime",
            "WildIslandCountUnderwater",
            "GeothermicalBaseCount",
            "AmountUnderwater",
            "GameUnderwater",
            "UnderwaterTradingRoutes",
            "ColonizedUnderwaterIslands",
            "UsedDivingAction",
            "SubmarinesBuilt",
            "DestroyedSubmarines",
        ),
        kinds=(
            "unit-submarine",
            "building-warehouse",
            "building-street",
            "building-farm",
            "building-field",
            "building-factory",
            "building-military",
            "building-simple",
            "world-nature",
            "world-resource",
            "world-balancing",
            "effect-ambient",
            "quest-puzzle",
            "quest-mapping",
            "quest-race",
            "item-combat",
        ),
        facts=(
            "The layer is not an asset: the datasets name it (WorldLayer UnderWater, Water and Air; Clime Normal and"
            " Underwater; IslandType Underwater; CameraLayer UnderWater, Normal and Far; BlockingType UnderwaterBuilding;"
            " BuildableType NeedsUnderwater and NotUnderwater; ObjectCondition CanDive); among the assets only the 22"
            " seed items name a clime (GeneratedFertilityClime: Normal on 21, Underwater on one), and no asset names a"
            " buildable rule.",
            "A building has an underwater twin by SwapUnderwaterGUID on 12 assets: the warehouse (10035) and its underwater"
            " warehouse (10033), the markethouse (10001) and the underwater markethouse (10238), the energy transmitter"
            " (40000001) and the underwater energy transmitter (40000002), and six streets: five (Street_Normal,"
            " Street_Enhanced, Street_Ecos, Street_Tycoons, Tech-Highway) point to Street_Underwater (12), which points back to"
            " Street_Normal (10); the second and third warehouse tier name no swap.",
            "A submarine founds the underwater kontor: BuildUnderwaterGUID names the underwater warehouse (10033) on seven"
            " assets (the Tycoons' and the Techs' trimarans, the Techs' submarine and their copies, a merchant fleet"
            " submarine and the trading submarine); a ship's only dive data is StartSubmerged on 19 assets (8"
            " Submarine, 6 SubmarineWarship, 3 ScannerSubmarine, a transporter and a flying unit).",
            "No asset holds a dive action or a dive item: the dive is the dataset ObjectCondition CanDive, the AI's"
            " goals DiveUp and DiveDown (UnitGoalPriorities) and the player action UsedUnderWaterCamera; the quest flag"
            " EnableUnderwaterCamera and the quest condition UnderwaterCameraActive switch the camera by quest.",
            "The three underwater warehouse tiers (10033, 10067, 10237) name AllowedWorldLayer UnderWater (the Ecos'"
            " Ark names Water) and 2, 4 and 8 passive trade slots; the underwater warehouse tiers and the markethouse are"
            " WarehouseWithGuns assets.",
            "The balancing holds MinUnderwaterIslandLength (Medium 112, Big 144), Movement (SubmarineIslandBlockerRadius"
            " 16384, EnableGhostDepthWater -8192 and EnableGhostDepthSub -73728, that is 4 tiles, -2 and -18),"
            " WorldSettings/DefaultWaterDepth -163840 (-40), and the camera's CameraHeightSubmerged -110592 (-27),"
            " CameraDistSubmerged 24576 (6) and CameraSubmergeJump 1228; the file stores 4096 times the value.",
            "The unit assets carry the layer by WalkingType (a submarine's is Submarine plus Size_1X1 and ShipMovement) and"
            " FlyVerticalSpeed (3 tiles a second, 12288, on 16 of 17 submarine assets that name it, one at 10240); the AllowedWorldLayer"
            " on a trade partner decides which layer trades.",
            "Underwater production is named, not marked: black_smoker_miner (the generic, gold, copper, uranium, iron and"
            " platinum), manganese_miner and manganese_harvesting_station, diamond_harvesting_station, algae_farm, the"
            " rubble_recycler and recycling_station, electronic_recycler, sea_current_turbine, geothermical_powerplant"
            " (two assets, one a third-party building) and geothermical_base; the clime that makes them underwater"
            " is not on the assets.",
            "The add-on's balancing (AddonBalancing) holds BlackSmoker (BlackSmokerTimerStart IntermediateNever, a black"
            " smoker time of 7200000 to 68400000 ms and the resources gold 2, copper 2, uranium 1, iron 1 and platinum 1"
            " by probability), WildIslandCountUnderwater (Small 1-2, Medium 2-3, Large 3-4 against 2-3, 4-5 and 6-7 for"
            " WildIslandCount) and GeothermicalBaseCount (1-2, 2-3, 3-4).",
            "RandomMapSettings gives every resource an AmountUnderwater by Spare, Medium and Plenty: oil 37000-50000,"
            " 60000-105000 and 600000-750000, coal, limestone, lobster, basalt and sand have amounts, and copper, gold, iron,"
            " uranium and recyclable materials hold -1 for all three.",
            "Beyond the buildings, 14 expedition items hold UnderwaterExpedition, four sea-mine items name the underwater"
            " mine object (40010031), 8 DeactivateBlackSmokerItem assets stop a smoker, and the AI's"
            " ShipSpawnLayers/UnderWater is named by Eco Warrior, Oil Baron, Supporter, Scientist and Rival (weights 0, 25"
            " and 110) while only the Oil Baron and the Scientist hold a main-island underwater module"
            " (CSLMainIslandUnderwaterModul).",
            "Underwater quests are templates of their own: MapQuestUnderWater (27), PuzzlePictureQuestUnderwater_Diver"
            " (14) and _Wale (12), SmuggleQuestObjectUnderwater (9), SubmarineAccidentQuest (16), FlotsamQuestUnderwater"
            " (3), TradingRaceQuestUnderWater (3) with TradingRaceQuestUnderWaterOpponent (5),"
            " UnderWaterQuestRoamerUnit (3) and the underwater escort station; the counters UnderwaterTradingRoutes,"
            " ColonizedUnderwaterIslands, UsedDivingAction, SubmarinesBuilt and DestroyedSubmarines count the player's use.",
            "The data holds the swap, the dive base, the camera values and the resource amounts; where the plateaus lie,"
            " how deep a building may stand, what the dive does to a unit and what the camera does at the border of the"
            " layer are not in any asset (the island files and the executable hold them).",
        ),
    ),
)
