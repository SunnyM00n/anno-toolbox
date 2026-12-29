"""The monument and monument event systems of 1800's reference sheet (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "monuments",
        "monuments",
        "Monuments: the multi-phase buildings that take goods and workforce, their construction news and the places "
        "where they count (victory, AI, quests)",
        features=(
            SSelector("Monument"),
            SSelector("MonumentColony"),
            SSelector("Monument_with_Shipyard"),
            SSelector("MonumentNewsTracker"),
        ),
        ui_features=(SSelector("MonumentScene"), SSelector("MonumentConsoleScene")),
        tags=(
            "Monument",
            "MicrophaseCount",
            "UpgradeTarget",
            "UnfinishedIcon",
            "FinishedIcon",
            "ShutdownText",
            "ShutdownThreshold",
            "MonumentFluff",
            "MonumentHeadline",
            "BackgroundImage",
            "ProgressbarHeight",
            "UIHideMonumentPhase",
            "EventUITexts",
            "MissingElectricityDescription",
            "MonumentEventsCategories",
            "MonumentUpgrade",
            "MonumentNoEventMurmur",
            "MonumentConstructionNews",
            "MonumentNews",
            "MaxProductivitySlowedPercentage",
            "MinProductivityAtRelease",
            "MonumentBuilding",
            "MonumentConfigs",
            "MonumentConfiguration",
            "ConditionMonumentProgress",
            "MonumentProgress",
            "MonumentFinished",
            "MonumentContextUseQuestArea",
            "MonumentBaseGUID",
            "ConditionQuestMonumentDestroyed",
            "VictoryConditionMonuments",
            "MonumentsAssetPool",
            "Monuments",
            "DataForNonMonumentTargets",
            "MonumentMenuTrigger",
            "MonumentRewardReady",
            "MonumentButtonPrompts",
            "MonumentConstruction",
            "HighLife_Monument",
            "ClickOwnSkyscraperMonument",
        ),
        kinds=("building-culture", "monument-event", "newspaper-tracker", "ui-scene"),
        facts=(
            "A monument is a production building with a Monument block: a chain of phases (MicrophaseCount 30 on the"
            " two examples read, UpgradeTarget the next asset), a blueprint, planned and finished picture per phase, a"
            " headline and fluff text, a shutdown text and a maintenance with a shutdown threshold of 0.4 of the supply."
            " 40 assets carry the block: 22 monuments, 12 with a shipyard (the arctic ones, heated), 6 colony monuments.",
            "It is built by supplying goods (its factory inputs), workforce and, for the industrialized ones, electricity:"
            " the console scene has one warning text each for missing electricity, goods, heat and workforce, and a colony"
            " monument has its own missing-electricity text. The workforce and electricity sheets list the blocks.",
            "Uniqueness: a monument carries a BuildingUnique (one of each type per area); the palace and the harbor"
            " warehouses use the same block.",
            "A news tracker reports the construction (started, finished, a phase starts or ends, stopped, slowed by"
            " missing workforce below 0.9 of the productivity, normal again) over a tracking window of two minutes.",
            "Monuments are counted elsewhere: the victory condition 'monuments' of the difficulty, a win-lose asset pool,"
            " quest conditions on progress and destruction (11 trigger quests, 4 status quests), the AI profiles' monument"
            " configuration (15) and the feedback descriptions' monument list (4).",
            "A monument offers event categories (the research centre does too; see monument-events) and shows an event UI"
            " (the scene has a prompt set and a label per state).",
        ),
    ),
    SSystem(
        "monument-events",
        "monuments",
        "Monument events: the timed exhibitions a finished monument hosts, their goods and workforce, the attractiveness "
        "they build and the rewards (build permits) it buys",
        features=(
            SSelector("MonumentEvent"),
            SSelector("MonumentEventCategory"),
            SSelector("MonumentEventReward"),
        ),
        ui_features=(SSelector("MonumentEventScene"),),
        tags=(
            "PreparationTime",
            "EventDuration",
            "NeededWorkforceAmount",
            "MaxUsableWorkforceAmount",
            "DescriptionFluff",
            "PotentialEventReward",
            "PotentialCategoryReward",
            "MaxPreparationAttractiveness",
            "MinPreparationAttractiveness",
            "PreparationGoods",
            "GoodsOrPool",
            "RewardThresholds",
            "NeededAttractiveness",
            "ReduceAttractivenessPerMinute",
            "MinAttractiveness",
            "MaxAttractiveness",
            "MinAttractivenessFactor",
            "MaxAttractivenessFactor",
            "RequirementText",
            "MonumentEventTypeSwitch",
            "MonumentVariations",
            "ShortSizeName",
            "CategoryDescriptionFluff",
            "SizeSelectionBackground",
            "BackgroundPreparation",
            "BackgroundRunning",
            "MonumentEventNews",
            "MonumentEventActiveArticle",
            "MonumentEventEndedArticle",
            "ConditionMonumentEventsActive",
            "MonumentEventGUID",
            "MonumentEventsActive",
            "MonumentEventsFinished",
            "CancelMonumentEvent",
            "MonumentExhibitionStarts",
            "MonumentEventFeedbackLabelStartPreparation",
            "MonumentEventFeedbackLabelSelectReward",
            "MonumentEventFeedbackLabelCollectReward",
            "MonumentEventCancelExhibition",
            "MonumentEventCollectReward",
            "MonumentEventShowDetails",
            "PreparationAttractivenessHeader",
            "MonumentEventTypeSwitchGroup",
            "MonumentNoEventTypeSwitchChoice",
        ),
        kinds=("monument-event", "building-culture", "building-permit", "newspaper-tracker", "ui-scene"),
        facts=(
            "18 events in 6 categories (an event category names its events: 'Architectural Wonders' has three sizes), each"
            " a thin asset (Standard, Text, Locked, MonumentEvent, Cost) with a preparation time and an event duration (the"
            " first, 'Modest Architectural Exhibition': 20 and 10 minutes), texts and two pictures.",
            "Preparation takes goods and workforce: PreparationGoods lists goods or goods pools with a minimum and maximum"
            " amount; the event needs a workforce amount and caps what can be used (5,000 and 10,000 for the first event;"
            " 18 events).",
            "The event builds attractiveness during its preparation (a minimum and a maximum, 100 to 400 for the first event) and"
            " loses 30 per minute after it; the reward thresholds ask a needed attractiveness (0, 100, 200, 300, 400) and name"
            " a reward asset each; 12 events also carry a minimum and a maximum attractiveness with factors.",
            "A reward (60 MonumentEventReward assets) is a list of build permits with an amount each (the first: three"
            " kinds of permit, 5, 2 and 2 of them); the permit source text 'World Fair Reward' is what such permits carry."
            " See build-permits.",
            "An event sets the ambient sound by type (a switch), has a monument variation index and requirement texts, and"
            " raises the visitor numbers of the tourism feedback (min and max visitors for the preparation, running and over"
            " states); the attractiveness feature names its score.",
            "Interface and news: an event scene with twelve feedback labels (start preparation, show details, pause delivery,"
            " resume, cancel, select and collect the reward, back), gamepad buttons for them, a news tracker with an"
            " active and an ended article per event group, a counter of finished events and quest conditions on running events.",
        ),
    ),
)
