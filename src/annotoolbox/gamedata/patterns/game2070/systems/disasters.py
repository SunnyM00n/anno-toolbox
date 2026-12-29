"""The disasters system of 2070's reference sheet: the disasters, their components, the weather and what fights them.

A ``Disaster`` asset names when it strikes (a probability curve, an impact building, limits) and a list of
``DisasterComponent`` assets (the fire, the explosion, the storm); the kinds of component are the dataset ``DisasterType``.
The base game's balancing adds the managers of the weather disasters (``game:Balancing/Tornado``, ``BlackTide``,
``NuclearFallout``, ``Tsunami``, ``IslandDisaster``). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "disasters",
        "disasters",
        "Disasters: the disaster assets and their components, the storms, the tornado and the tsunami, the balancing that "
        "starts them, the buildings that fight or cause them and the items that change the odds",
        features=(
            SSelector("Disaster"),
            SSelector("DisasterComponent"),
            SSelector("Storm"),
            SSelector("Tornado"),
            SSelector("Tsunami"),
            SSelector("Weather"),
            SSelector("BlackTideCleanUp"),
            SSelector(
                "DefaultValues",
                "^game:Balancing/(Fire|Disease|Crime|DisasterManager|BlackTide|NuclearFallout|Tornado|Tsunami|IslandDisaster)$",
            ),
            SSelector(
                "DefaultValues",
                "^(game:(Building/(ImpactDisaster|DisasterDecreaseProbability)|Hitpoints/Fire|Disaster|Storm|Tornado|Tsunami)"
                "|features:DisasterUpgrade/)",
            ),
            SSelector("DataSetItem", "^(DisasterType|CG_Disaster)/"),
        ),
        tags=(
            "ImpactDisaster",
            "DisasterUpgrade",
            "AdditionalDisasterProbability",
            "DisasterDecreaseProbability",
            "DisasterProbability",
            "BlackTideProductivity",
            "BlackTideOnDestroyProbability",
            "MinDisasterCheckTimePercent",
            "MaxDisasterCheckTimePercent",
            "Disasters",
            "IslandDisaster",
            "TsunamiCooldown",
            "StormEffectGUID",
            "FireFeedback",
            "CrimeFeedback",
            "NuclearFeedback",
            "DisasterTypeIcons",
        ),
        kinds=(
            "disaster-disaster",
            "disaster-component",
            "disaster-weather",
            "building-public",
            "building-academy",
            "quest-mission",
            "item-island",
            "upgrade-global",
        ),
        facts=(
            "26 Disaster assets: Fire, Disease, Crime, the nuclear disaster (an intro and three), the academy's, the oil"
            " rig's, the bad storm, the tsunami, each in Easy, Medium and Hard, and one good storm; 26 DisasterComponent"
            " assets are their parts, typed by DisasterType (Fire, Disease, Explosion, Crime, CrimeSource, CrimeVisited,"
            " BlackTide, NuclearExplosion, NuclearFallout, Storm, Tsunami).",
            "A Disaster has a ProbabilityCurve, a cooldown and check interval, the impact buildings it needs (the homes of"
            " an island, the nuclear plant, the oil rig, the geothermal plant) and a progress step; a building names the"
            " disaster it can cause or fight in Building/ImpactDisaster (the homes, the fire station, police station and"
            " hospital, two academies, two farms, a factory).",
            "Seven Storm assets (SommerRain, Storm and Smog each in three difficulties) name an effect asset"
            " (StormEffectGUID) that is a BuildingUpgradeGlobal; three Tornado assets (Easy, Medium, Hard) hold the damage"
            " radius, the speed, the damage per timeout, the messages and the impact sounds.",
            "The balancing starts the world's disasters: Tornado (GlobalEcoBalanceTrigger -3, MinPause 25200000 ms,"
            " MaxPause 43200000 ms, the three tornado assets), Tsunami (TsunamiCooldown 28800000, 21600000 and 14400000 ms"
            " for Easy, Medium, Hard; the tsunami asset), BlackTide (EcoEffect -500), NuclearFallout (EcoEffect -500,"
            " Duration 2700000 ms), IslandDisaster (the four storm disasters every island has) and a DisasterManager with"
            " delays and chances for twister, sandstorm and storm.",
            "A farm or factory slowed by the black tide names BlackTideProductivity (25 buildings); the oil rig and the oil"
            " baron's tanker name BlackTideOnDestroyProbability; six BlackTideCleanUp assets are the disaster control"
            " units, the effluent pump and a test item.",
            "Items and upgrades change the odds: AdditionalDisasterProbability on 17 global upgrades and nine energy"
            " items, DisasterDecreaseProbability on three channels and three global upgrades, DisasterUpgrade (healing and pursuit"
            " times of the three institutions) on 238 global upgrades, and DisasterProbability in the cost block of the"
            " research and other items.",
            "A mission names its disasters in GameSettings/GameWorld/Disasters (21 scenario, three endless, three"
            " challenge and four world-event missions); the setup's CG_Disaster is a dataset (Off, Easy, Medium, Hard) with"
            " no asset behind it.",
            "The data holds the curves, the limits and the components; how a disaster spreads over an island, how a"
            " building is healed and how the fight ends are not in any asset.",
        ),
    ),
)
