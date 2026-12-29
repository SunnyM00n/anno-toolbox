"""The population system the games share: the population groups and levels, the residences and what makes a
resident content (docs/system-patterns-1800.md, "The shared systems"). Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "population-needs",
        "population",
        "Population and needs: the groups and levels of the residents, the residences, the happiness thresholds and the"
        " upgrades a need gives",
        features=(
            SSelector("PopulationLevel7"),
            SSelector("PopulationGroup7"),
            SSelector("ResidenceBuilding"),
            SSelector("ResidenceBuilding7_Colony"),
            SSelector("ResidenceBuilding7_Arctic"),
            SSelector("ResidenceBuilding7_BuildPermit"),
            SSelector("ResidenceBuilding-Unique"),
            SSelector("ResidenceUpgradeFeature"),
        ),
        ui_features=(SSelector("ObjectmenuResidenceScene"), SSelector("ObjectMenuResidenceSceneHappinessConfig")),
        tags=(
            "Residence7",
            "PopulationLevel7",
            "PopulationInputs",
            "PopulationOutputs",
            "HappinessThreshold",
            "ResidenceHappinessFactor",
            "ResidenceUpgrade",
            "PopulationUpgrade",
            "NeedProvideNeedUpgrade",
            "NeedsSatisfactionNews",
            "UnlockNeeded",
            "NeededProgressLevel",
        ),
        kinds=("population-group", "building-residence"),
        facts=(
            "A population group (PopulationGroup7) holds its levels (PopulationLevel7); a residence (ResidenceBuilding and"
            " its colony, arctic, permit and unique variants) takes its residents from a level and lists what they ask for"
            " as inputs and outputs of the level (PopulationInputs, PopulationOutputs).",
            "There is no Need asset: a need is a good the level asks for. What"
            " a satisfied need gives is an upgrade (ResidenceUpgrade, PopulationUpgrade) that unlocks at a happiness"
            " threshold or a progress level (UnlockNeeded, NeededProgressLevel).",
        ),
    ),
)
