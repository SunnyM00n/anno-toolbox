"""The orbit systems of 2205's reference sheet: the orbital station and the Moon's central tech unit.

The orbital station is a session of its own where astronauts from the three regions make knowledge in laboratories that
heat up; the central tech unit is a quest-driven set of objects on the Moon that a player restores reactor by reactor
(docs/reference/asset-patterns.md, "Anno 2205"). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "orbit",
        "orbit",
        "The orbital station: the base, the modules, the laboratories that turn astronauts into knowledge, the heat they"
        " give off and the configuration that places them",
        features=(
            SSelector("OrbitBase"),
            SSelector("OrbitModule"),
            SSelector("OrbitLaboratory"),
            SSelector("OrbitTube"),
            SSelector("OrbitSlotAsset"),
            SSelector("OrbitConfiguration"),
            SSelector("SessionOrbit"),
            SSelector("Region", "^Orbit$"),
            SSelector("Sector", "^Sector DLC02$"),
            SSelector("Goods", "^(Knowledge|Astronauts)"),
            SSelector("AstronautCamp"),
            SSelector("PopulationGroup", "orbit"),
            SSelector("PopulationLevel", "orbit"),
        ),
        ui_features=(
            SSelector("ObjectmenuLaboratoryFrame"),
            SSelector("InfoLayerIcon", "Astronaut"),
            SSelector("InfoTip", "(?i)orbit|astronaut|knowledge|heat"),
            SSelector("Portrait", "Astronaut"),
        ),
        tags=(
            "OrbitBase",
            "OrbitBuilding",
            "OrbitConnector",
            "OrbitModule",
            "OrbitLaboratory",
            "OrbitSlotAsset",
            "EmittedHeat",
            "HeatEffects",
            "HeatLayerColors",
            "ModuleEffectBonus",
            "PercentualProductivityBonus",
            "ProductionReductionPercentage",
            "AstronautProfileAsset",
            "IndustryTypeLaboratoryMapping",
            "OrbitNotificationConfiguration",
            "ScienceIntervalDuration",
            "PercentualSpawnIntervalReductionPerHangar",
            "DestructionAmountForAchievement",
            "ActiveResearchKnowledgeCosts",
            "=Knowledge",
            "=AstronautsEarth",
            "=AstronautsArctic",
            "=AstronautsMoon",
            "=HeatLayer",
            "=OrbitModulesDestroyed",
        ),
        movies=(r"ObjectmenuAstronautCamp|ObjectmenuLaboratory",),
        kinds=("orbit-building", "session-orbit", "session-region", "session-sector", "goods-goods"),
        facts=(
            "The station is content pack 'dlc02' (all its assets are in that pack's folder; its sector is 'Sector DLC02'"
            " and 28 achievements are in the pack's category). It is one session (SessionOrbit) in a region of its own (Orbit) with a"
            " population group and level of its own (the astronauts). Its base, the"
            " 'A.D.A.M. Mainframe' (OrbitBase), is also a space port: it carries the SpacePort block with all six"
            " destinations, a third-party character and a shield generator.",
            "A station is built from three kinds of buildings that all carry OrbitBuilding: 7 modules (OrbitModule, each"
            " with EmittedHeat and a description), 5 laboratories (OrbitLaboratory, one per industry: the configuration"
            " maps HiTech, Heavy, Biotech, Energy and Agriculture to a laboratory) and 1 connector (OrbitTube). A build"
            " costs credits and an item and needs a build permission (Cost/RequiresBuildPermission, PermissionCost).",
            "The place of a building is a graph, not a free choice: OrbitConfiguration lists 5 nodes (OrbitSlotAsset, each"
            " with the sides it connects: Top, Right, Bottom, Left) that the connector joins.",
            "A laboratory makes the Knowledge good from astronauts: its Factory input is one of AstronautsEarth,"
            " AstronautsArctic or AstronautsMoon (the three goods the astronaut camps of the regions make) and its output"
            " is Knowledge, with 10 optional inputs (goods that raise the output).",
            "Heat is the station's balance: every module and laboratory gives off EmittedHeat (a cooling module is"
            " negative), the amount falls with the distance between buildings (HeatReductionPerDistance, CoolingReduction"
            "PerDistance, a splitting factor), and a laboratory lists eight HeatEffects bands from freezing to overheating:"
            " the middle bands cost nothing and the outer ones cut its output (ProductionReductionPercentage), each with a"
            " text and an icon. The configuration holds nine tint colors for the heat layer (HeatLayerColors).",
            "A module also changes a laboratory directly: a laboratory lists ModuleEffectBonus entries (an emitting module"
            " and a PercentualProductivityBonus, reduced by distance through EffectReductionPerDistance).",
            "Knowledge is spent by the science: 55 research assets list ActiveResearchKnowledgeCosts. The station counts in"
            " intervals (ScienceIntervalDuration, 10 minutes) and ten notifications are named in"
            " OrbitNotificationConfiguration (new modules, new research, radius increased, over- and underheating,"
            " research halted, rocket launch countdown and confirmation, interval concludes, knowledge points).",
            "A module can be destroyed: a warning dialog has its own texts, and an achievement counts destroyed modules"
            " (DestructionAmountForAchievement, the event OrbitModulesDestroyed).",
            "The station draws traffic of its own: feedback vehicles for trade, astronauts and the orbit, flights between"
            " buildings, and a hangar shortens the spawn interval (PercentualSpawnIntervalReductionPerHangar).",
            "The data holds no formula for how heat spreads (the per-distance values are the inputs of the engine's"
            " calculation) or how a bonus and a heat band combine; both are the engine's.",
        ),
    ),
    SSystem(
        "central-tech-unit",
        "orbit",
        "The Moon's central tech unit: four stages of one structure and six reactors that are restored by quests",
        features=(
            SSelector("CentralTechUnit"),
            SSelector("CentralTechUnitReactor"),
            SSelector("CentralTechUnitReactorActive"),
        ),
        ui_features=(
            SSelector("ObjectmenuCentralTechUnit"),
            SSelector("ObjectmenuCentralTechUnitReactor"),
            SSelector("PlayerCounterContextPool", "(?i)reactor"),
        ),
        tags=(
            "CentralTechUnit",
            "CentralTechUnitReactor",
            "OnReactorActivated",
            "NeededSpecialists",
            "NeededSpecialistsAmount",
            "ReactorLinkEffectTexture",
            "ReactorLinkScrollSpeed",
            "ObjectVisibilityObjectLabel",
        ),
        movies=(r"ObjectmenuCentralTechUnit|ObjectmenuCentralTechUnitReactor",),
        kinds=("reactor-central-tech",),
        facts=(
            "The unit is content pack 'dlc03' (all its assets are in that pack's folder). It is four assets"
            " (CentralTechUnit, levels 0 to 3, named 'AI Personality Storage') chained by"
            " Upgradable/NextGUID. They are quest objects: the story moves a level on when a reactor comes online, and the"
            " level's OnReactorActivated action list (an Actions tree) switches the visibility of labeled groups of the"
            " map (SetA/SetB vegetation and buildings: the dead site turns into a restored one).",
            "A reactor is a pair of assets, a decommissioned one (CentralTechUnitReactor, 6) and an active twin"
            " (CentralTechUnitReactorActive, 6), linked by the decommissioned asset's Upgradable/NextGUID. The pair differs"
            " in the beam to the unit (ReactorLinkHeight, Thickness, Tiling, ScrollSpeed; the active one adds"
            " ReactorLinkEffectTexture) and the icon.",
            "Restoring a reactor costs specialists and one good: NeededSpecialists names one of four specialist items"
            " (the reactors share them in pairs) and NeededSpecialistsAmount a number per reactor (150 to 100,000); each"
            " reactor's Upgradable/UpgradeCost is 50 of one good, a different one for each of the six (Biopolymers,"
            " Robots, Aluminum, Microchips, Superalloys, RareEarthElements).",
            "The story drives it: six session story quests of the last act show the old reactor icon in the quest tracker,"
            " and a counter pool lists all reactors for the act's final quest. Two interface frames show the unit's stages"
            " (three stage tooltips and a final stage) and a reactor's source.",
            "Nothing here is a system by itself: the unit has no production, supply or upkeep, only the staged visuals,"
            " the specialist price and the quest links.",
        ),
    ),
)
