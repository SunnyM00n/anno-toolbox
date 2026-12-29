"""The eco balance system of 2070's reference sheet: the island's environment account, its states, who changes it and what it does.

The eco balance (2070: ``EcoBalance``) is a number per island that buildings, trees, items and disasters push; its section
of the base game's balancing (``game:Balancing/EcoBalance``, the defaults of ``properties.xml``) holds the borders of the
seven states, the pollution and fertility curves and the buildings that are neutral ruins. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "eco-balance",
        "eco-balance",
        "Eco balance: the island's environment account, the borders of its states, the buildings, items and disasters "
        "that change it, the fertility and pollution it drives and the setup's island mix",
        features=(
            SSelector(
                "DefaultValues",
                "^game:Balancing/(EcoBalance|BlackTide|NuclearFallout|Fertilityinfo|NeutralBuildingsDamagePerMinute|NeutralBuildingsInfolayer)$",
            ),
            SSelector(
                "DefaultValues",
                "^(game:(Farm/Fertility|NeutralEcoBalanceBuilding/|RandomMapSettings/)|features:GlobalUpgrade/EcoBalanceBonus)",
            ),
            SSelector(
                "DataSetItem",
                "^(EcoEffectType|EnvironmentalState|FertilityCorruption|Fertility|CG_IslandEcoBalance|CG_Fertilities|OverlapType)/",
            ),
            SSelector("NeutralEcoBalanceBuilding"),
            SSelector("EcoBalanceQuest"),
            SSelector("CleanNeutralEcoBuildingItem"),
            SSelector("FarmBuilding", "^(final_storage|monitoring_station|river_filter_plant|mine_green_offensive)$"),
            SSelector("AcademyBuilding", "^scientist_academy$"),
            SSelector(
                "SimpleProductionBuilding",
                "^(waste_incinerator|deacidification_station|weather_control_base|ozone_maker_base|ozone_maker_green_offensive)$",
            ),
            SSelector("PublicBuilding", "^town_center_supporter$"),
            SSelector("SimpleBuilding", "^(ancient_weather_control_station|automated_sewage_plant|eden_generator)$"),
        ),
        tags=(
            "ActiveEcoEffect",
            "InactiveEcoEffect",
            "InActiveEcoEffect",
            "EcoEffectType",
            "EcoEffectFadingSpeed",
            "EcoBalanceBonus",
            "EcoBalance",
            "IslandEcoBalance",
            "GlobalEcoBalance",
            "CheckEcobalanceGreaterThan",
            "CheckEcobalanceLessThan",
            "bBadEcoBalance",
            "Fertility",
            "FertilityBehaviour",
            "GeneratedFertility",
            "DemandQuoteEcoFactor",
            "EnvironmentalStateBorders",
            "MinOverlapFactor",
            "EcobalanceTooltip",
            "Ecobalance_positive",
            "Ecobalance_negative",
            "Ecobalance_nuclear",
        ),
        kinds=(
            "building-eco",
            "building-farm",
            "building-factory",
            "building-simple",
            "item-island",
            "upgrade-global",
            "quest-island",
            "disaster-disaster",
            "ai-character",
        ),
        facts=(
            "The balancing's EcoBalance section gives the borders of the seven states (the dataset EnvironmentalState):"
            " Perfect 500 to 999, Outstanding 50 to 499, Promising 1 to 49, Neutral from -24, Critical -199 to -25, Alarming"
            " -499 to -200, Disastrous -999 to -500; an island-size factor of 4096 for Small, Medium and Big; a world factor"
            " of 3686; a pollution curve of eight points, PollutionFadeTime 30000, MinOverlapFactor 35 and"
            " NeutralEcobalanceBuildings (eight assets).",
            "Fertility follows the balance by a curve (dataset FertilityCorruption: EcoFertility and TycoonFertility, six"
            " points each, 25 or 50 percent at the bottom to 175 at +500); FertilityBehaviour names the crops that use the"
            " Tycoons' curve (Rice, Vegetables, Truffles, Grapes); 18 farms name a Fertility.",
            "A building changes the balance through its MaintenanceCost: ActiveEcoEffect and InactiveEcoEffect (stored times"
            " 4096), EcoEffectType (the bucket: Base, ProductionBuilding, EcosEcobalanceBuilding, TycoonEcobalanceBuilding,"
            " BlackTide, Tree, NuclearFallout, Item), EcoEffectFadingSpeed and OverlapType. 119 buildings carry an active"
            " effect; 14 name the Ecos' bucket and three the Tycoons'.",
            "Fourteen buildings raise the balance: the Ecos' ozone maker, weather control, monitoring station, river filter"
            " plant, the town center of the supporters, the green offensive's ozone maker, mine and scientist academy, and"
            " three scenario buildings; the Tycoons' waste incinerator, deacidification station and final storage.",
            "Six NeutralEcoBalanceBuilding assets are three ruins that pollute (the abandoned factory -100, a rocket -175,"
            " a sewage outlet -200; each names its CleanedVersion) and the three cleaned versions, which carry no effect.",
            "Items and global upgrades change a building's effect by MaintenanceCostUpgrade (ActiveEcoEffect,"
            " InActiveEcoEffect) and the global balance by GlobalUpgrade/EcoBalanceBonus (an absolute value; two assets).",
            "A black tide and nuclear fallout each set an EcoEffect of -500 in the balancing (the fallout lasts"
            " 2700000 ms); a Disaster asset can be limited by CheckEcobalanceLessThan or CheckEcobalanceGreaterThan (four"
            " assets), and two animals carry bBadEcoBalance.",
            "The setup chooses the mix of clean and polluted islands by IslandEcoBalance (the dataset CG_IslandEcoBalance:"
            " neutral, positive, negative, mixed); the endless and challenge missions set it in their RandomMapSettings, and"
            " the Eco Warrior's budget events name IslandEcoBalance and GlobalEcoBalance.",
            "The interface shows the balance in the info layer (Ecobalance_negative, Ecobalance_positive,"
            " Ecobalance_nuclear), the info bar's EcobalanceTooltip and two news texts (increased, decreased).",
            "The balancing's TaxData holds a DemandQuoteEcoFactor per population level (one value per state); the data"
            " holds the curves, the borders and the per-building effects, and how the account adds them up is in no asset.",
        ),
    ),
)
