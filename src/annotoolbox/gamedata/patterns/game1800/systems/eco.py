"""The eco balance of 1800's reference sheet: the scenario system (Eden Burning) with three island qualities, the
providers on buildings and ruins, the monoculture rule of the farms, the events and look it drives and its panel.

(docs/reference/asset-patterns.md, "Anno 1800".)
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "eco-balance",
        "eco",
        "Eco balance: the balancing of the three qualities, the providers on buildings and ruins, the monoculture of the "
        "farms, the buffs and items that change it, the counters, the incident and the look, and the panel",
        features=(
            SSelector("EcoSystemFeature"),
            SSelector("EcoSystemBuff"),
            SSelector("ScenarioRuinEco"),
        ),
        ui_features=(SSelector("IslandBarPollutionScene"),),
        tags=(
            "EcoSystemFeature",
            "QualityConfiguration",
            "BaseRegeneration",
            "ForestationImpact",
            "Forestation",
            "Algae",
            "AnimalConfiguration",
            "EventConfiguration",
            "EffectConfiguration",
            "ImpactOnLUTBlending",
            "AudioConfiguration",
            "EcoSystemProvider",
            "AffectedQuality",
            "DeltaValue",
            "MonoCulture",
            "EcoSystemProviderUpgrade",
            "DeltaValueUpgrade",
            "EcoSystemUpgrade",
            "WaterRegenerationUpgrade100",
            "SoilRegenerationUpgrade100",
            "AirRegenerationUpgrade100",
            "EcoSystemFactor",
            "ConditionMonoCulture",
            "EcoQualityWater",
            "EcoQualitySoil",
            "EcoQualityAir",
            "EcoQualityDeltaWater",
            "EcoQualityDeltaSoil",
            "EcoQualityDeltaAir",
            "IslandHealth",
            "SetupLoseConditionIslandHealth",
            "PerQualityConfiguration",
            "EcoTendencyConfiguration",
            "IslandHealthConfiguration",
            "MonoCultureHighlight",
            "HasPollution",
        ),
        kinds=(
            "building-factory",
            "building-farm",
            "item-guildhouse",
            "buff-other",
            "ui-config",
            "feature-infrastructure",
        ),
        facts=(
            "Scenario-unique: the system runs only in the Green Game Jam scenario (Eden Burning, content folder eoy21), on one"
            " island. The base game's asset list carries the schema and the balancing; the scenario's own list overlays the"
            " building values, the item upgrades and the farm monoculture (449 overlay assets, of them 38 providers, 47 item"
            " upgrades and 11 monocultures).",
            "The account: one balancing asset (EcoSystemFeature 667) holds three qualities, Water, Soil and Air, each with a"
            " BaseValue (850) and a BaseRegeneration (25), a ceiling of 1,000 and, for Air, the ForestationImpact. The island"
            " health is their mean in percent. It is a stock that integrates a rate per minute, not a sum of current effects.",
            "A building or object takes part through EcoSystemProvider: AffectedQuality (Water by default) and a DeltaValue"
            " from -1,000 to 1,000, points per minute at full productivity. The block sits on 204 assets of the base list"
            " (factories, farms, resources, the ruins) but only 23 set a value; the scenario overlay sets 38 more.",
            "Ruins are providers too: ScenarioRuinEco (15 assets, the scenario's ruins) are ownerless objects with a fixed"
            " negative DeltaValue on Air, Soil or Water (-3 to -12).",
            "The farm's monoculture is a neighbour rule: MonoCulture gives an EcoImpactRadius, a CropType and a"
            " SoilDeltaWithOverlap per crop type (the same crop is negative, another crop positive). 45 farm and recipe assets"
            " carry the block in the base list, empty; the radius, crop and overlap values are set by the scenario overlay"
            " only. The build mode shows the rule (StreetOverlayFeature/MonoCultureHighlight).",
            "Items and buffs: EcoSystemProviderUpgrade on a guild house item (19 in the base list, 47 in the overlay) changes a"
            " provider's DeltaValue as a flat value or a percentage (DeltaValueUpgrade); an EcoSystemBuff (15) changes a"
            " quality's regeneration (the three ...RegenerationUpgrade100 values, the heat wave -30, a cleaned spill +20).",
            "What it drives: the homes' illness chance (IncidentInfectionChanceFactors/Illness/EcoSystemFactor, 50, and the"
            " illness thresholds in EventConfiguration), the animals shown (AnimalConfiguration), the algae in the harbor, the"
            " sound states (AudioConfiguration), the colour grade of the whole picture (EffectConfiguration:"
            " ImpactOnLUTBlending per quality) and the scenario's lose condition (an island health setup,"
            " LoseWhenEcoQualityFallsTo).",
            "For quests and triggers the player counters hold EcoQualityWater, Soil and Air, their three deltas, Forestation"
            " and IslandHealth; a trigger condition asks for monoculture (ConditionMonoCulture).",
            "The panel is one scene asset (IslandBarPollutionScene): per quality two thresholds (250 and 750) with an icon and"
            " a tooltip, the island health breakdown texts and the tendency limits (stable below 1, slowly changing below 5).",
            "The older, separate pollution of the base game is not this system: HasPollution (96 assets) and"
            " HappinessFeature/Pollution score the attractiveness of a building's surroundings.",
        ),
    ),
)
