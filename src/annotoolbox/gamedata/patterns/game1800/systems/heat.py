"""The heat system of 1800's reference sheet: the arctic region's heaters, the buildings and homes that need warmth.

(docs/reference/asset-patterns.md, "Anno 1800".)
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "heat",
        "heat",
        "Heat: the heater and its range, the buildings and homes that need warmth, the heat pipes, the upgrades and the "
        "warnings",
        features=(
            SSelector("HeatFeature"),
            SSelector("Heater_Arctic"),
            SSelector("CityInstitutionBuildingHeated"),
        ),
        ui_features=(SSelector("ObjectmenuResidenceScene"),),
        tags=(
            "Heated",
            "RequiresHeat",
            "MissingHeatInfolayer",
            "HeatProvider",
            "MinProductivityPercentToProvideHeat",
            "MissingHeatNotification",
            "HeaterUpgrade",
            "HeatRangeUpgrade",
            "HeatValue",
            "NoHeatFactor",
            "HeatStates",
            "HeatPipeEffects",
            "ShowHeatCriticalIconThreshold",
            "FactoryHeatedAmbientSwitch",
            "FactoryNoHeatAmbientSwitch",
            "MenuAmbientSwitchGroup",
            "MissingHeat",
            "HeatTabText",
            "HeatText",
            "HeatEffect",
            "Heating",
            "BlockHeatProvider",
            "ResidenceAdditionalHeatKey",
            "HeaterHeatRangeUpgradeKey",
            "PopulationInputBenefitAdditionalHeatKey",
        ),
        kinds=("building-heater", "building-residence", "building-service", "feature-infrastructure"),
        facts=(
            "Heat belongs to the arctic region: a heater (Heater_Arctic, one asset) carries a HeatProvider block (the schema"
            " gives it a range, a flag whether it provides heat now, the productivity it needs to provide any, and the"
            " notification when heat turns off) and the buildings in range are warm.",
            "A building asks for warmth through Heated: RequiresHeat, ProductivityFactorWhenMissingHeat (what a cold"
            " building keeps of its productivity; its default is not stored in any asset) and MissingHeatInfolayer (the"
            " warning icon). 33 assets carry the block: the arctic homes (a home can have NoHeatFactor), the arctic"
            " factories and free-area buildings, the arctic monuments with a shipyard and the heated institution.",
            "Residents take heat as a need: a population level's input has a HeatValue (the relative heat satisfaction the"
            " good provides, 13 levels) next to its happiness and money values; a home with no heat reads NoHeatFactor.",
            "The feature (HeatFeature) holds the seven heat pipe pieces, the heat states over the happiness states (a"
            " threshold, a PaMSy context and an ambient sound switch each), the warning and critical icon thresholds and the"
            " ambient switches for a heated or cold factory.",
            "Upgrades: a guild house item changes the range (HeaterUpgrade/HeatRangeUpgrade, one item); the item keys name"
            " the residence's extra heat and the population input's heat benefit.",
        ),
    ),
)
