"""The electricity system of 1800's reference sheet: power plants, the buildings they electrify, the wires and poles.

(docs/reference/asset-patterns.md, "Anno 1800".)
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "electricity",
        "electricity",
        "Electricity: the power plants and their range, the buildings that are electrified, the wires and poles, the "
        "upgrades and the warnings",
        features=(
            SSelector("ElectricityFeature"),
            SSelector("PowerplantBuilding"),
            SSelector("FarmBuilding_Electrifiable"),
            SSelector("FactoryModuleElectric"),
        ),
        ui_features=(SSelector("ObjectmenuProductionScene"), SSelector("MonumentConsoleScene")),
        tags=(
            "Industrializable",
            "MandatoryIndustrialization",
            "BoostedByIndustrialization",
            "TransporterIndustrializationFactory",
            "TransporterIndustrializationWarehouse",
            "IndustrializableUpgrade",
            "ProvideIndustrialization",
            "Electrifiable",
            "ElectricityBoost",
            "ElectrifiedEffect",
            "ShowPowerInObjectMenu",
            "Powerplant",
            "IndustrializationDistance",
            "PowerplantUpgrade",
            "IndustrializationRangeUpgrade",
            "ElectricityBoostUpgrade",
            "ElectricityUnlock",
            "ElectricityModifier",
            "MissingElectricity",
            "MissingElectricityDescription",
            "MissingElectricityInfotip",
            "IconElectrifiedPastureInput",
            "ElectricFactoryTransporter",
            "ElectricWarehouseTransporter",
            "BlockCityPowerPlant",
            "BlockProductionPowerPlant",
            "BlockProductionElectricityNeeder",
            "ProductionSimpleElectricityNeeder",
            "HarborCoastalElectricityNeeder",
            "PowerplantIndustrializationRangeUpgradeKey",
        ),
        kinds=("building-powerplant", "building-module", "building-farm", "feature-infrastructure"),
        facts=(
            "Electricity is a range, not an account, and the game calls it industrialization: a power plant"
            " (PowerplantBuilding, five assets) carries a Powerplant block with an IndustrializationDistance (35 to 500)"
            " and every factory inside it is supplied; the schema describes the distance as the range below which every"
            " factory is supplied to 100 % electricity. The one industrialization type is Powerplant.",
            "A building takes part first through Industrializable (334 assets): MandatoryIndustrialization (51: it does not"
            " work without power; 18 malls, the tower restaurants, monuments, some factories and the three electric modules),"
            " BoostedByIndustrialization (69: factories, 21 restaurants, farms; the boost applies) and the transporters it"
            " uses when powered (TransporterIndustrializationFactory and ...Warehouse).",
            "Then the Electrifiable block gives the effect: ElectricityBoost (the boost to productivity and"
            " shipyard construction speed, 0 is neutral), ElectrifiedEffect (the effect asset applied while it is"
            " electrified) and ShowPowerInObjectMenu. The block sits on 292 assets: factories, multi factories, monuments,"
            " restaurants, malls, slot factories, shipyards and the electric farm and module templates.",
            "The wires and poles are ten asset slots of one feature (ElectricityFeature: five wire pieces, five pole pieces"
            " for straight, crossing, corner, T-crossing and railway).",
            "Upgrades: an item or buff changes the plant's range (PowerplantUpgrade/IndustrializationRangeUpgrade), the"
            " boost (IndustrializableUpgrade/ElectricityBoostUpgrade) or powers a building outright"
            " (ProvideIndustrialization: 15 items and 3 buffs). The upgrade blocks are on every guild house item and"
            " buff (806) and filled on a few: 1800's pattern of one block per effect family on every item.",
            "A region switches electricity on with ElectricityUnlock; the missing-power text sits on the monuments"
            " (MissingElectricityDescription) and the research centre, the object menu shows the power line.",
            "The construction AI has its own switches for plants and electricity needers (GlobalConstructionAIBalancing:"
            " Block... and ...ElectricityNeeder).",
        ),
    ),
)
