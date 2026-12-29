"""The quest systems of 2205's reference sheet: the quests, their conditions and actions, the objects, the pools and the story.

2205 writes a quest as one flat asset (the Quest block with trees of conditions and actions inside it); pools select which
quest is offered and the session story lines chain them (docs/reference/asset-patterns.md, "Anno 2205"). Nothing
here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "quests",
        "quests",
        "Quests: the quest families, the Quest, QuestOptional and Reward blocks, the starters and the messages",
        features=(
            SSelector("MainQuest"),
            SSelector("OptionalQuest"),
            SSelector("EventQuest"),
            SSelector("EventQuestOptional"),
            SSelector("CounterMeasureQuest"),
            SSelector("MetaQuest"),
            SSelector("PickUpQuest"),
            SSelector("ExplorationQuest"),
            SSelector("TutorialQuest"),
            SSelector("Quest"),
        ),
        ui_features=(SSelector("NotificationConfiguration", "(?i)quest"), SSelector("InfoTip", "(?i)quest")),
        tags=(
            "QuestOptional",
            "PreConditionList",
            "WinConditions",
            "WinConditionCompletionOrder",
            "OnQuestStart",
            "OnQuestSucceeded",
            "OnQuestFailed",
            "OnQuestEnd",
            "QuestGiver",
            "HasExclusiveQuestGiver",
            "HasStarterObject",
            "StarterObject",
            "StarterObjectCompletionOrder",
            "StarterMessage",
            "InvitationMessage",
            "SuccessMessage",
            "FailureMessage",
            "StoryText",
            "QuestTimeLimit",
            "LatencyTimer",
            "NeededProgressLevel",
            "QuestSessionDependencies",
            "QuestBlackList",
            "QuestCategory",
            "QuestActivation",
            "QuestTrackerVisibility",
            "IsMilestoneQuest",
            "IsAbortable",
            "MaxCallOut",
            "MaxSolveCount",
            "Reward",
            "RewardPoolLink",
            "FakeReward",
            "AutoGenerateActiveSessionCondition",
            "=QuestFakeRewardGained",
        ),
        movies=(r"QuestTracker|AssignmentCenter|ResourceCollectionPopup",),
        kinds=(
            "quest-main",
            "quest-optional",
            "quest-event",
            "quest-counter-measure",
            "quest-other",
            "quest-dominance",
        ),
        facts=(
            "A quest is one asset of a family template (MainQuest 29, OptionalQuest 628, EventQuestOptional 360, MetaQuest 71,"
            " TutorialQuest 55, EventQuest 28, CounterMeasureQuest 48, PickUpQuest 9, ExplorationQuest 6, Quest 88 and the"
            " dominance quests): every one has the Quest, PreConditionList and Reward blocks, and the optional families add"
            " QuestOptional.",
            "The Quest block holds the quest: the giver (a profile), the story text, the messages for start, success,"
            " failure and abort, the time limit, the progress levels it may start at, the sessions it depends on and how"
            " often it may be called or solved.",
            "A quest starts when its PreConditionList holds (a condition, or sub conditions); it is solved when its"
            " WinConditions hold, a vector completed in parallel, in order or one of them (WinConditionCompletionOrder).",
            "Four action lists run at the quest's points: OnQuestStart, OnQuestSucceeded, OnQuestFailed and OnQuestEnd (the"
            " schema: the end list runs after the failed one, whatever the outcome).",
            "An optional quest may start from an object (StarterObject, HasStarterObject) and has an invitation message; a"
            " counter-measure quest answers a sector effect and can be bound to that effect's session.",
            "A reward is the Reward block: credits, goods, items, a link to a reward pool and a fake reward, a text the"
            " quest tracker shows that has no effect; the schema says a reward is claimed in the assignment center or given"
            " when the quest ends.",
            "The conditions and the actions are templates found inside the trees (the quest-logic system).",
        ),
    ),
    SSystem(
        "quest-logic",
        "quests",
        "Quest conditions and actions: the templates a pre-condition list, a win condition and an action list are made of,"
        " and the triggers that run them",
        features=(SSelector("Trigger"), SSelector("PlayerCounterContextPool")),
        tags=(
            "PlayerCounter",
            "CounterAmount",
            "CounterScope",
            "RelativeToQuestStart",
            "SubConditionCompletionOrder",
            "ShowInQuestTracker",
            "QuestTrackerIcon",
            "ConditionQuestStateQuestGUID",
            "ConditionQuestStateStates",
            "SubTriggers",
            "TriggerCondition",
            "TriggerActions",
            "AutoSelfUnlock",
            "ActionList",
            "=ConditionPlayerCounter",
            "=ConditionObjectSpawned",
            "=ConditionObjectPrebuilt",
            "=ConditionActiveRegion",
            "=ConditionStarterObject",
            "=ConditionAlwaysTrue",
            "=ConditionAlwaysFalse",
            "=ConditionObjectStarter",
            "=ConditionEvent",
            "=ConditionTowBoatQuest",
            "=ConditionScanner",
            "=ConditionPicturePuzzleQuest",
            "=ConditionCollectQuest",
            "=ConditionActiveSession",
            "=ConditionDeliveryQuest",
            "=ConditionTradeRoute",
            "=ConditionTimer",
            "=ConditionEventSpecialActionUsed",
            "=ConditionObjectInteraction",
            "=ConditionSessionLoading",
            "=ConditionDestroyObject",
            "=ConditionUpgradeMonument",
            "=ConditionUnlocked",
            "=ConditionEventDelivery",
            "=ConditionQuestState",
            "=ConditionTracking",
            "=ConditionEscortQuest",
            "=ConditionEventSessionUnitCounter",
            "=ConditionQuestTransportation",
            "=ConditionMoveVehicle",
            "=ConditionObjectSelected",
            "=ConditionFollowObject",
            "=ConditionEventSession",
            "=ConditionScience",
            "=ConditionHappyEvent",
            "=ConditionSectorOwner",
            "=ConditionPopulationNeeds",
            "=ConditionMilitaryDefeated",
            "=ConditionStaticResult",
            "=ConditionInternalStorage",
            "=ConditionVotingPeriod",
            "=ConditionOnlySyntheticsOnAnIsland",
            "=ConditionAreaClaimed",
            "=ActionEnableQuest",
            "=ActionStartQuest",
            "=ActionEndQuest",
            "=ActionSetObjectVisibility",
            "=ActionTriggerThirdpartyNotification",
            "=ActionTriggerMainFeedbackNotification",
            "=ActionTriggerSideFeedbackNotification",
            "=ActionTriggerVoicePlayback",
            "=ActionTriggerReward",
            "=ActionUnlockAsset",
            "=ActionLockAsset",
            "=ActionSetTutorialHighlight",
            "=ActionExecuteScript",
            "=ActionActivateFactory",
            "=ActionWinGame",
            "=ActionLoseGame",
            "=ActionPlayCameraSequence",
            "=ActionPlayMovie",
            "=ActionPlaySound",
            "=ActionQueueEventSession",
            "=ActionStartObjectSequence",
            "=ActionChangeGUIDVariation",
            "=ActionRegisterTrigger",
            "=ActionDeleteObjects",
            "=ActionSpawnObjects",
            "=ActionTimerPause",
            "=ActionIncreaseWorldMarketTradeRouteLimit",
            "=ActionForceTradeOffer",
            "=ActionUnForceTradeOffer",
        ),
        kinds=("meta-trigger", "meta-target", "meta-counter-pool"),
        facts=(
            "The sub conditions of a list nest a PreConditionList in turn, with a completion order for them.",
            "A Trigger is a condition with actions: its TriggerCondition (mostly ConditionAlwaysTrue or a quest state), its"
            " sub triggers and its TriggerActions. The same shape is used inside a quest: an entry of WinConditions is a"
            " Trigger (template AutoCreateTrigger) with a TriggerCondition. 173 assets are triggers of their own; quest"
            " pools, story lines, intermediate levels and the main quests carry one, and a trigger may unlock itself"
            " (AutoSelfUnlock).",
            "A counter is the player's: ConditionPlayerCounter names the counter (PlayerCounter), a context asset it counts"
            " for, an amount, a scope (Global, Region or Account) and whether it counts from the quest's start; it is the"
            " most used condition (1,232), then ConditionObjectSpawned (1,180) and ConditionObjectPrebuilt (544).",
            "Most of the other conditions are for the quest sorts (deliver, collect, tow, track, escort, destroy, scan, move"
            " a vehicle), for the objects a quest spawns and for the event sessions; the actions are mostly to enable or"
            " start a quest, show an object, notify or unlock (ActionEnableQuest 377, ActionSetObjectVisibility 273,"
            " ActionTriggerThirdpartyNotification 225, ActionUnlockAsset 215).",
            "The vocabulary here is what the install uses, as value tags (47 conditions and 29 actions; the dominance,"
            " espionage, corporation and special action ones are tags of their own systems): the engine's list of"
            " templates is in the schema, and a name that starts with Condition or Action is one.",
        ),
    ),
    SSystem(
        "quest-objects",
        "quests",
        "Quest objects: what a quest puts on the map (visible, hidden, walking, to collect, to drag, to destroy, to scan),"
        " the quest givers and the beacons",
        features=(
            SSelector("VisualQuestObject"),
            SSelector("VisualQuestObjectGenerator"),
            SSelector("QuestObject"),
            SSelector("QuestObjectWalker"),
            SSelector("QuestObjectFeedback"),
            SSelector("HiddenQuestObject"),
            SSelector("WalkingQuestObject"),
            SSelector("PointOfInterestVehicle"),
            SSelector("QuestBeacon"),
            SSelector("Collectable"),
            SSelector("CollectableQuestObject"),
            SSelector("CollectablePicturePuzzle"),
            SSelector("DraggableQuestObject"),
            SSelector("DraggableThirdPartyQuestObject"),
            SSelector("DraggableAttacker"),
            SSelector("DraggableTracker"),
            SSelector("DestructibleQuestObject"),
            SSelector("DestructibleQuestObjectWalker"),
            SSelector("DestructibleAttackerQuestObject"),
            SSelector("Scanner"),
            SSelector("QuestGiverEarthFly"),
            SSelector("QuestGiverEarthShip"),
            SSelector("QuestGiverMoonDrive"),
            SSelector("QuestGiverMoonHover"),
            SSelector("ClickableInactiveQuestGiver"),
        ),
        tags=(
            "QuestObject",
            "QuestObjectCategory",
            "Collector",
            "Scanner",
            "Draggable",
            "Collectable",
            "=ConditionScanner",
            "=ConditionCollectQuest",
            "=ConditionTowBoatQuest",
            "=ConditionDestroyObject",
        ),
        movies=(r"QuestTracker|AssignmentCenter|ResourceCollectionPopup",),
        kinds=(
            "questobject-visual",
            "questobject-collectable",
            "questobject-draggable",
            "questobject-destructible",
            "questobject-scanner",
            "unit-quest-giver",
        ),
        facts=(
            "The objects a quest uses are assets of their own templates, each with the QuestObject block (a category title,"
            " a feedback object) beside the usual object blocks; a quest names them in its conditions and spawns them with"
            " an action.",
            "The template says how the player handles the object: a Collectable is picked up by a collector vehicle, a"
            " Draggable is towed (with or without an attack of its own), a Destructible is shot, a Scanner vehicle scans;"
            " a walker is the same moving on foot.",
            "A quest giver is a vehicle or an object on the map (QuestGiverEarthFly, EarthShip, MoonDrive, MoonHover, and"
            " a clickable inactive one): the quest names it as its giver (Quest/QuestGiver is a profile).",
            "The projects (balance, pickup, ornamental) are quest objects too, with the QuestObject block; the sector"
            " projects system holds them.",
        ),
    ),
    SSystem(
        "quest-pools",
        "quests",
        "Quest pools: the pools that choose which quest is offered, the pools of rewards and of objects, and the"
        " pools of spawn areas",
        features=(
            SSelector("QuestPool"),
            SSelector("QuestPool_ThirdParty"),
            SSelector("RewardPool"),
            SSelector("RegionRewardPool"),
            SSelector("ObjectPool"),
            SSelector("AssetPool"),
            SSelector("SpawnAreaPool"),
        ),
        tags=(
            "QuestPool",
            "Groups",
            "QuestGroup",
            "SubPools",
            "SessionDependencies",
            "QuestLimit",
            "PoolCooldown",
            "QuestCooldown",
            "CooldownOnQuestStart",
            "CooldownOnQuestEnd",
            "IsTopLevel",
            "CountForQuestLimit",
            "RewardPool",
            "RegionRewardPool",
            "RewardPoolLink",
            "ObjectPool",
            "AssetPool",
            "AreaPool",
        ),
        movies=(r"QuestTracker|AssignmentCenter|ResourceCollectionPopup",),
        kinds=("quest-pool", "quest-reward-pool", "quest-object-pool", "session-spawn-area"),
        facts=(
            "A QuestPool (71, and 24 for the third parties) chooses quests: a list of quests with a weight, a list of quest"
            " groups, sub pools with a priority (lower comes first, equal priorities are drawn by weight), a limit on the"
            " quests it runs at once and cooldowns for the pool and for a solved quest.",
            "A pool is top level or called by a parent pool; it can be tied to sessions (it only picks while one of them is"
            " running) and it carries a Trigger, so a story step or a quest state unlocks it.",
            "A RewardPool (54) and a RegionRewardPool (8) are pools of what a Reward block may give (980 rewards link to"
            " one); an ObjectPool (63) lists objects with the regions each is valid for (the schema's words) and an"
            " AssetPool (6) is a pool with an object and a mesh of its own.",
            "SpawnAreaPool (6) is a pool of spawn areas (AreaPool); the spawn areas are the session-spawn-area kind.",
            "CountForQuestLimit (a quest counts against the global and the pool limits) is in the schema; no asset sets it.",
        ),
    ),
    SSystem(
        "session-story",
        "quests",
        "Session story: the story quests of a session (with a place on the map), their quest lines and what they hand over",
        features=(SSelector("SessionStoryQuest"), SSelector("SessionStoryQuestLine")),
        ui_features=(SSelector("InfoTip", "(?i)story"),),
        tags=(
            "SessionStoryQuest",
            "SessionStoryLine",
            "SessionStoryQuestLine",
            "QuestLine",
            "QuestLineParts",
            "TeaserText",
            "POILabel",
            "POIInfolayer",
            "POIHighlight",
            "VisibilityTriggerQuest",
        ),
        movies=(r"QuestTracker|AssignmentCenter|ResourceCollectionPopup",),
        kinds=("quest-session-story", "quest-session-story-line"),
        facts=(
            "A SessionStoryQuestLine (13) is the story of one session: the SessionStoryQuest block lists the quests"
            " (QuestLine, triggered in that order) and which belong to which part (QuestLineParts); it carries a Trigger"
            " and Locked blocks.",
            "A SessionStoryQuest (287) is an ordinary quest (the quests system's blocks) that is one step of such a line.",
            "The line is shown on the map as a point of interest: a label (12), an info layer (13) and a visibility"
            " trigger quest (12). TeaserText (the assignment center's description) and POIHighlight are in the schema;"
            " no asset sets them.",
            "A project is handed over as the reward of a line (BalanceProject, PickupProject and OrnamentalProject name the"
            " quest or line that activates them).",
        ),
    ),
)
