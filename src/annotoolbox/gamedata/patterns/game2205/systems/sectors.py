"""The sector systems of 2205's reference sheet: the sectors, their effects and their projects.

A `Sector` asset is a place of the world map with the sessions that may be played in it; an effect changes the buildings
and residents of a sector, a project is a building a story quest hands over (docs/reference/asset-patterns.md, "Anno 2205").
Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "sectors",
        "sectors",
        "Sectors: the places of the world map, the sessions each may be played in, what it starts with and its warehouse limit",
        features=(
            SSelector("Sector"),
            SSelector("EventSector"),
            SSelector("StarterObject Dock Point"),
            SSelector("StarterObject Enter/Leave Point"),
            SSelector("StartpositionMarker"),
            SSelector("TradeRouteFeedbackMarker"),
            SSelector("TradeRouteFeedbackPier"),
        ),
        ui_features=(SSelector("StrategicViewFrame"),),
        tags=(
            "Sector",
            "SectorRegion",
            "PossibleSessions",
            "SectorPortrait",
            "StartProducts",
            "StartItems",
            "BaseProductCapacity",
            "ForceInvisibility",
            "ScaleUniform",
            "StartSpacePort",
            "StartSpacePortUnlock",
            "ConditionTradeRouteSourceSector",
            "ConditionTradeRouteTargetSector",
            "=ConditionSectorOwner",
        ),
        movies=(
            r"StrategicView|SessionSelection|SessionTitle|SessionOvertake|SessionOvertakePopup|RerollConfirmation|Docks|RightClickMenu",
        ),
        kinds=(
            "session-sector",
            "session-region",
            "session-earth",
            "session-moon",
            "session-polar",
            "session-marker",
        ),
        facts=(
            "A Sector asset (18) has the Sector block only (with Standard, Text and Locked): its region (SectorRegion),"
            " the sessions it may be played in (PossibleSessions, a list of session assets: 14 of the 18 list some), a"
            " portrait shown on the session selection and a scale for its button in the strategic view.",
            "What a sector starts with is data of the sector: start products (StartProducts: a Type and an Amount, Credits"
            " in the install), start items (StartItems, one sector) and the warehouse limit without warehouses"
            " (BaseProductCapacity, the schema's words).",
            "Its space port level and the unlock that upgrades it are on the sector (9 of 18; the spaceports system).",
            "Two EventSector assets carry the Sector block with an EventSessionPool (a cooldown, a cost to provoke an event"
            " and a list of event sessions with their notifications and starter quest): the places the event sessions run"
            " from (the event-sessions system, not written yet).",
            "Quests and achievements see a sector through conditions: ConditionSectorOwner (11) and, for a trade route,"
            " a source and a target sector (88 and 72 of the achievements, the rest quests and effects).",
        ),
    ),
    SSystem(
        "sector-effects",
        "sectors",
        "Sector effects: the permanent and the temporary effects of a sector, the military ones, and the upgrades and"
        " conditions they carry",
        features=(
            SSelector("PermanentSectorEffect"),
            SSelector("TemporarySectorEffect"),
            SSelector("MilitarySectorEffect"),
            SSelector("ScalingCost", "^SectorEffectRerollCost"),
        ),
        tags=(
            "SectorEffect",
            "IsPermanent",
            "IsPositiveEffect",
            "IsMilitary",
            "PossibleForRegion",
            "SubEffect",
            "SectorEffectType",
            "SectorEffectDuration",
            "SectorEffectCooldown",
            "SectorEffectQuests",
            "SectorEffectSound",
            "SectorEffectSoundStart",
            "SectorEffectSoundEnd",
            "SuccessfulFollowupFakeQuests",
            "HackerAttackStrength",
            "MaxVignetteIntensity",
            "QuestEndsVignette",
            "Vignette",
            "UseTimeOfDay",
            "TimeOfDay",
            "Rain",
            "MilitarySectorEffect",
            "MilitaryEffectType",
            "MilitaryEffectDuration",
            "MilitaryEffectQuests",
            "MilitaryEffectGoodsTheft",
            "MilitarySpawningRule",
            "MilitaryVignette",
            "MilitaryVignetteIntensity",
            "TradeRouteEfficiency",
            "BuildingEffect",
            "AffectedObjects",
            "AffectedIndustry",
            "DescriptionFluff",
            "DescriptionSubline",
            "SatisfactionFactor",
            "CorporationScalingValue",
            "=HackerAttack",
            "=SolarEclipse",
            "=SolarFlares",
            "=GoodsTheft",
            "=IslandOccupation",
        ),
        movies=(
            r"StrategicView|SessionSelection|SessionTitle|SessionOvertake|SessionOvertakePopup|RerollConfirmation|Docks|RightClickMenu",
        ),
        kinds=("science-sector-effect", "military-difficulty"),
        facts=(
            "A sector effect is an asset of one of three templates, all with the SectorEffect block (is it permanent, is"
            " it mainly positive, the regions it may occur in, a weight for the random choice and an optional sub effect):"
            " PermanentSectorEffect (63), TemporarySectorEffect (9) and MilitarySectorEffect (9).",
            "What an effect does is the upgrade blocks a research effect has: FactoryUpgrade (output and maintenance"
            " shares, the logistic use) and PopulationUpgrade (satisfaction) on the buildings and residents a"
            " BuildingEffect names (AffectedObjects, an industry), with description texts. BuildingEffect is the same block"
            " on the dominance effects (150) and the research building effects (28): three systems share one shape.",
            "A temporary effect has a duration, a cooldown, the quests that are its side of it (SectorEffectQuests), a"
            " vignette (a weather look) and sounds for its start and end; its type is HackerAttack (4), Smog, SolarEclipse"
            " or SolarFlares, and a hacker attack takes a share of the credit account over the time (HackerAttackStrength).",
            "A temporary or military effect starts only when its PreConditionList holds: quest states, a player counter"
            " such as the corporation level, an unlock, or a trade route of a product between two sectors.",
            "A military effect has a type (GoodsTheft 3, SpaceportOccupation 2, IslandOccupation 2, Spaceport, Warehouses),"
            " a duration, the groups it spawns near a place (MilitarySpawningRule: a group name, a number of groups and"
            " whether they patrol) and what it does to the trade feedback of the port and the distribution center; the"
            " military system gives the groups.",
            "Four ScalingCost assets (SectorEffectRerollCost for Earth, the arctic, the Moon and the tundra) hold a price"
            " as a CorporationScalingValue (an interval, a step and a maximum); the counter-measure quests of the quests"
            " system answer an effect.",
            "An effect is picked by weight among those possible for the region; the data holds no rule for when one"
            " starts, how often or which sector (open: the engine decides).",
        ),
    ),
    SSystem(
        "sector-projects",
        "sectors",
        "Sector projects: the balance, pickup and ornamental projects a story quest hands over, and the states of an"
        " ornamental one",
        features=(
            SSelector("BalanceProject"),
            SSelector("BalanceProjectGhost"),
            SSelector("PickupProject"),
            SSelector("PickupProjectGhost"),
            SSelector("OrnamentalProject"),
            SSelector("OrnamentalProjectGhost"),
            SSelector("OrnamentalState"),
        ),
        ui_features=(SSelector("ObjectmenuProjectFrame"),),
        tags=(
            "BalanceProject",
            "LogisticNeed",
            "LogisticAmount",
            "BalanceOutputProductTooltip",
            "PickupProject",
            "GeneratedProduct",
            "GenerationSpeed",
            "StorageLimit",
            "SessionStoryLine",
            "SessionStoryQuestLine",
            "OrnamentalProject",
            "OrnamentLink",
            "PossibleStates",
            "OrnamentState",
            "OrnamentSequence",
            "WeatherState",
            "influenceWeatherState",
            "StateDescription",
            "ProjectProductivityTooltip",
        ),
        movies=(r"ObjectMenuProject",),
        kinds=("building-factory", "questobject-project", "quest-session-story-line"),
        facts=(
            "A project is a building (Building, Object, Mesh, Selection, a SoundEmitter) that a session story quest line"
            " switches on as its reward; each template has a ghost twin with the Slot block, the place it is built on.",
            "A balance project (BalanceProject, 9) makes energy through its Factory output in six of the nine and, in three,"
            " supplies one basic need to every construction area (LogisticNeed and LogisticAmount, the schema's words); it"
            " names the quest that activates it (BalanceProject/SessionStoryQuest).",
            "A pickup project (PickupProject, 14) generates one product that the player picks up: a product asset or a"
            " pool, a time per ton and a storage limit in tons (the schema's words).",
            "An ornamental project (OrnamentalProject, 9) controls one class of ornamental buildings (OrnamentLink: StatueOfLiberty,"
            " Stabilizer, Hotel and others) and has a list of states; an OrnamentalState (15)"
            " gives the sequence of the ornament, a description text and the weather state it may set (Storm, Orkan,"
            " Apocalyptic, WeatherOfDoom).",
            "A balance project names a quest (SessionStoryQuest), a pickup project a quest line (SessionStoryLine) and an"
            " ornamental project a quest line (SessionStoryQuestLine): the session-story system holds those assets.",
        ),
    ),
)
