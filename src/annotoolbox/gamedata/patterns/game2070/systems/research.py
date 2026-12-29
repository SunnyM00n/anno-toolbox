"""The research and academy system of 2070's reference sheet: the three research buildings, their assortments, the research projects and the discovery pools.

2070 has no tech tree. Research is a task-based production: an academy or laboratory (``AcademyBuilding``) runs one entry of
its ``Assortment`` at a time, paid in credits, licenses, goods and items (``ItemBuildCost``), and the result is an item. The
research projects (``ResearchDummyItem``) name a pool (``ItemDiscoveryPool``) from which the item is drawn. Nothing here was
run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "research-academy",
        "research",
        "Research and the academy: the three research buildings and what their assortments sell, the research projects and"
        " the discovery pools they draw from, the cost block every item carries and the upgrades that speed it up",
        features=(
            SSelector("AcademyBuilding"),
            SSelector("ResearchDummyItem"),
            SSelector("ItemDiscoveryPool"),
            SSelector(
                "DefaultValues",
                "^(game:(TaskBasedProduction/|Balancing/(AcademyItemDiscoveryPool|LaboratoryBonusItemPool)$|GUIBalancing/AcademyFrame)|"
                "features:(TaskBasedProductionUpgrade/|ItemBuildCost/|ItemDiscoveryPool/|"
                "Item/(TechnologyCategory|ScienceItemType|ItemScienceTooltip|AcademyEffectText)))",
            ),
            SSelector(
                "DataSetItem",
                "^(ItemTechnologyCategory|ScienceItemType)/|^IntermediateLevel/Intermediate(Academy|Laboratory|Science)|"
                "^AssetCategory/(Science|Laboratory|Academy)$",
            ),
        ),
        tags=(
            "TaskBasedProduction",
            "MaxBoost",
            "ResidentsNeededForMaxBoost",
            "BonusAssetProductionChance",
            "MinDisasterCheckTimePercent",
            "MaxDisasterCheckTimePercent",
            "AccumulateNews",
            "Assortment",
            "ProductionFinishedNews",
            "ResearchFinishedPositiveNews",
            "ResearchFinishedNegativeNews",
            "ResearchDummyItem",
            "LicenseAmount",
            "DiscoveryPool",
            "DiscoveryProbability",
            "ItemPool",
            "AcademyItemDiscoveryPool",
            "LaboratoryBonusItemPool",
            "ItemBuildCost",
            "ItemCost",
            "ItemProductCost",
            "ItemResourceCost",
            "ConstructionTime",
            "DisasterProbability",
            "TaskBasedProductionUpgrade",
            "AssetDiscoveryChance",
            "ProductionTimeFactor",
            "ScienceItemType",
            "TechnologyCategory",
            "ItemScienceTooltip",
            "AcademyEffectText",
        ),
        kinds=(
            "building-academy",
            "building-task-production",
            "item-research",
            "item-discovery-pool",
            "item-economy",
            "upgrade-global",
            "item-island-upgrade",
        ),
        facts=(
            "No asset holds a technology tree: research is TaskBasedProduction (11 assets: the three research buildings, stored as four AcademyBuilding"
            " records because techs_academy appears twice, four shipyards, the missile platform, the airport and the supporter"
            " ship, and six property sections), and each building lists what it can make in TaskBasedProduction/Assortment.",
            "Three research buildings (AcademyBuilding): techs_academy 10078 (needs IntermediateAcademy, influence radius 20,"
            " ResidentsNeededForMaxBoost 1200, 247 assortment entries), techs_laboratory 10077 and scientist_academy 10240 (both"
            " need IntermediateLaboratory, radius 14, ResidentsNeededForMaxBoost 500, 24 entries each); all have MaxBoost 20480"
            " (5.0, stored times 4096).",
            "Only the laboratory and the scientists' academy have an accident window (MinDisasterCheckTimePercent 25,"
            " MaxDisasterCheckTimePercent 75) and BonusAssetProductionChance 15; their upkeep differs (ActiveEnergyCost 40960 against 0,"
            " ActiveEcoEffect -32768 against 163840) and the plain academy names no accident window.",
            "The academy's 247 entries are 227 items (BuildingUpgradeGlobal 151, VehicleUpgradeItem 51, SeedsItem 10, six"
            " ResearchDummyItem, six DeactivateBlackSmokerItem, one ArkEffectItem and others, all ScienceItemType Technology)"
            " and 20 text entries; a cost is 500 to 50000 credits (227 entries), 100 to 1000 licenses (137) and 15 to 120 minutes;"
            " its entries need IntermediateAcademy (125), IntermediateScience3 and IntermediateScience4 (51 each).",
            "The laboratory and the scientists' academy list 24 items each (ScienceItemType Module: ten ResourceFillItem,"
            " three VehicleUpgradeItem, three IslandProductionUpgradeItem and eight others such as RepairBuilding, EMP and"
            " StealthItem), at 750 to 5000 credits, no licenses and 10 to 45 minutes; their entries need"
            " IntermediateLaboratory (10), IntermediateAcademy (7), IntermediateScience1 (5) and IntermediateScience2 (2);"
            " 23 of the 24 name ItemBuildCost/DisasterProbability (5 percent on 13, 10 on 5, 15 on 5).",
            "The 15 ResearchDummyItem assets (eight base ones, 60944 and 61214-61220, and seven of the add-on,"
            " 40000185-87, 40000189-91 and 40000199) are projects of the academy: ConstructionTime 30, 60, 90 or 120 minutes and the"
            " same number as"
            " LicenseAmount (Military, Ecologic and Energy 120, Public 90, Production and Vehicle 60, Special and Resource 30),"
            " DiscoveryProbability 100 in all, and ItemBuildCost/DiscoveryPool naming one ItemDiscoveryPool.",
            "There are 59 ItemDiscoveryPool assets; the pools of the projects hold: Vehicle 44 (48 in the add-on's), Production 44,"
            " Special 19, Public 14, Military 5, Ecologic 22, Energy 21 (24) and the resource research's SeedPool 11;"
            " 29 pools hold four items; most of the rest are named for one building or ship type (CoalPowerPlantPool, SubmarinePool and so on).",
            "Two more pools sit in the base game's balancing: AcademyItemDiscoveryPool (14 items) and LaboratoryBonusItemPool (16 items);"
            " ItemTechnologyCategory is a dataset (Research, Seeds, Production, Special, Public, Energy, Ecology, Vehicles) and"
            " Item/TechnologyCategory is set on 252 items.",
            "The cost block ItemBuildCost is on 847 items in all (not only research ones): ItemResourceCost (credits 200 to 150000 on 304"
            " assets; licenses 30 to 1000 on 176), ItemProductCost (goods, 243), ItemCost (items, 219) and ConstructionTime (340,"
            " the ships among them); ScienceItemType is named on 317 assets, 16 of them Relic.",
            "Upgrades touch research through TaskBasedProductionUpgrade (a block on 295 upgrade assets): ProductionTimeFactor is"
            " set by four (-25 and 25 on two global upgrades, -10 on a global building upgrade, -50 on a world patron action) and"
            " AssetDiscoveryChance by three; the shipyards run on the same TaskBasedProduction fields.",
            "The data holds no list of what a player has researched and no prerequisites between items: an item is gated by an"
            " intermediate level (ConstructionPrecondition/NeedsIntermediateLevel) only; where the discovered items are kept no"
            " asset says.",
        ),
    ),
)
