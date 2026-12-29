"""The energy system of 2070's reference sheet: the island's account, the shortage curve, the plants and who pays.

The worked example of a 2070 system module (docs/reference/asset-patterns.md, "Anno 2070"). 2070's energy is one account per
island and player: what the plants make (``ActiveEnergyProduction`` of a building's ``MaintenanceCost``) against what the
buildings draw (``ActiveEnergyCost``), and a section of the base game's balancing that turns the supply into a speed. That
section is not an asset: it sits in the ``DefaultValues`` of ``properties.xml`` (``game:Balancing/Energy``), which the
system level reads as an asset of the template ``DefaultValues`` (``patternsystem2070.with_config``). Nothing here was run in
the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "energy",
        "energy",
        "Energy: the island's energy account, the shortage curve of the balancing, the plants and transmitters that "
        "make it, the buildings that draw it and the items that change both",
        features=(
            SSelector("DefaultValues", "^game:Balancing/Energy$"),
            SSelector("DefaultValues", "^(game:MaintenanceCost|features:MaintenanceCostUpgrade)/"),
            SSelector("DataSetItem", "^(EnergyState|OverlapType)/"),
            SSelector("FactoryBuilding", "^(coalpowerplant|nuclearpowerplant)$"),
            SSelector("LinkedObjectProductionBuilding", "^(wind_park|offshore_wind_park|sea_current_turbine)$"),
            SSelector(
                "SimpleProductionBuilding",
                "^(cogeneration_power_station|energy_transmitter|underwater_energy_transmitter)$",
            ),
            SSelector("FarmBuilding", "^(solar_tower|hydroelectric_powerplant|geothermical_powerplant)$"),
            SSelector("WarehouseWithGuns"),
            SSelector("IslandEnergyProductionUpgradeItem"),
        ),
        tags=(
            "ActiveEnergyProduction",
            "InactiveEnergyProduction",
            "ActiveEnergyCost",
            "InactiveEnergyCost",
            "InActiveEnergyProduction",
            "InActiveEnergyCost",
            "MinimumEnergyLevel",
            "OverlapType",
            "ProductivityPerResident",
            "EnergyCost",
            "ChannelEnergyCostUpgrade",
            "WarningLevel",
            "CooldownLevel",
            "MaxEffectLevel",
            "ShortageMaxProductivityFactor",
            "ShortageMinProductivityFactor",
            "ProductivityPercentPerSecond",
            "ShortageMaxProductionTimeFactor",
            "Energy",
        ),
        kinds=(
            "building-factory",
            "building-farm",
            "building-task-production",
            "building-warehouse",
            "building-military",
            "building-propaganda",
            "item-island-upgrade",
            "upgrade-global",
            "item-channel",
        ),
        facts=(
            "The base game's balancing has one Energy section (the defaults of properties.xml, Balancing/Energy) with"
            " WarningLevel 110, CooldownLevel 100, MaxEffectLevel 30, ShortageMaxProductivityFactor 25,"
            " ShortageMinProductivityFactor 100, ProductivityPercentPerSecond 4096 and ShortageMaxProductionTimeFactor 500;"
            " the schema calls CooldownLevel the end of the gray area, in percent of the consumed energy.",
            "A building takes part through its MaintenanceCost block: ActiveEnergyProduction and ActiveEnergyCost while it"
            " works, InactiveEnergyProduction and InactiveEnergyCost while it is off, MinimumEnergyLevel, OverlapType and"
            " ProductivityPerResident. The values are stored times 4096 (a coal plant's 245760 is 60 units).",
            "No home carries an energy value (no ResidenceBuilding names an energy field); 166 buildings carry an"
            " ActiveEnergyCost: farms 53, factories 40, ornaments 17, monuments 12, public buildings 9, and the task,"
            " simple, academy, propaganda, market, support and military ones.",
            "Fifteen assets make energy: coalpowerplant 60 and nuclearpowerplant 500 (factories), wind_park 15,"
            " offshore_wind_park 30 and sea_current_turbine 25 (linked-object producers), cogeneration_power_station 70"
            " (a simple producer), solar_tower 120, hydroelectric_powerplant 500 and the add-on's geothermical_powerplant 750"
            " (farms), and six of the eight WarehouseWithGuns assets, the Kontors (6 units, 8 for the underwater ones: the basic supply).",
            "The two energy transmitters (energy_transmitter, underwater_energy_transmitter) are simple producers with no"
            " energy production value of their own; no asset holds the link between two islands or its percentage.",
            "Overlap is a dataset (NoOverlap, EcoBalance, WindEnergy, Cogeneration, Wasteincinerator): it is set on eight"
            " buildings (the two wind parks, the cogeneration plant, the waste incinerator and the four eco buildings"
            " that clean by radius), and two of them (cogeneration, waste incinerator) have a ProductivityPerResident curve.",
            "MinimumEnergyLevel is set on 22 buildings: 75 on ten (fire station, police station, hospital, the three"
            " propaganda buildings and the mobile shield generator, the underwater defence battery, the advanced defence"
            " turret, the defence platform), 90 on three (harbour defence turret, repair dock, the AI's shipyard), 100 on the"
            " missile launching platform, 0 on the relocation turrets and the pirates' cannons.",
            "Items and global upgrades change the values through MaintenanceCostUpgrade (flat, then percentage): the block"
            " names ActiveEnergyCost, ActiveEnergyProduction, and, spelled with a capital A in the items,"
            " InActiveEnergyCost and InActiveEnergyProduction; IslandEnergyProductionUpgradeItem has 34 assets.",
            "A propaganda channel has its own EnergyCost (11 mood channels and one goods channel), and its upgrade is"
            " ChannelEnergyCostUpgrade.",
            "The datasets name the state of an account (EnergyState: Critical, Shortage, Normal, OverProduction); the"
            " strategy map's Energy page (GUIBalancing/MarketplaceFrame/Pages/Energy) lists the buildings of the filter by"
            " group.",
            "Where the accounting itself is (supply, the transfer between islands, the news of a shortage) no asset says:"
            " the data holds the curve and the per-building values only.",
        ),
    ),
)
