"""The older pollution system of 1800's reference sheet: the base game's island pollution from heavy buildings
(docs/reference/asset-patterns.md, "Anno 1800"), not the scenario's eco balance (``eco.py``).
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "pollution",
        "pollution",
        "The older pollution: a flag on heavy buildings, the happiness it costs and the conditions and cards that read it",
        features=(SSelector("HappinessFeature"),),
        ui_features=(SSelector("AttractivenessPopup"), SSelector("ObjectmenuResidenceScene")),
        tags=(
            "HasPollution",
            "Pollution",
            "HappinessWithoutPollution",
            "HappinessWithMaxPollution",
            "IslandPollutionHigherThan",
            "PaMSyIslandPollution",
            "PollutionCardConfig",
            "MaxListedFactories",
            "PollutionIcon",
            "PollutionInfotip",
        ),
        kinds=("building-factory", "feature-economy", "participant-profile"),
        facts=(
            "HasPollution is a flag in a building's Culture block next to a negative Attractiveness (96 assets: 49 campaign"
            " objects, 28 multi-factories, 10 heavy factories, 5 heavy free-area buildings); the island's pollution is the"
            " sum of those attractiveness values.",
            "HappinessFeature/Pollution turns it into happiness: +5 without pollution, -20 at the maximum, along a curve"
            " of steepness 0.005 (one asset, the happiness balancing).",
            "Readers: 22 participant message sets and the global config test 'island pollution higher than' (23), five AI"
            " profiles have a message for it; the residence's object menu shows a pollution icon and info tip; the"
            " attractiveness popup lists up to 100 polluting factories on a card.",
            "It is a base game system with a texture in the renderer; it is not Eden Burning's eco balance (water, soil and"
            " air; the eco-balance system), which has its own factory block (EcoSystemProvider).",
        ),
    ),
)
