"""The quest and story systems of the reference sheet: story lines and pools, objectives with their starters and
windows, the sequences, and the notifications (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "story-lines",
        "quests",
        "Story lines and quest pools: the graph that runs a quest (story line, quest line, quest entry), the pools that "
        "start story lines, the triggers that fire them and what they unlock",
        features=(
            SSelector("QuestConfig"),
            SSelector("QCSideQuestPoolConfig"),
            SSelector("StoryLine"),
            SSelector("QuestLine"),
            SSelector("QuestEntry"),
            SSelector("QuestPool"),
            SSelector("Trigger"),
            SSelector("TriggerQuest"),
            SSelector("TriggerIntermediateLevel"),
            SSelector("ThirdPersonQuest"),
        ),
        ui_features=(SSelector("UiConfigQuests"),),
        tags=(
            "QuestComponent",
            "QuestComponentConnector",
            "StorylineVariables",
            "StoryLines",
            "StorylineAsset",
            "ActionStartStoryline",
            "IsStorylineLocationMandatory",
            "UniqueAmongAllParticipants",
            "MandatoryParticipants",
            "QuestPool",
            "TriggerSetup",
            "TriggerCondition",
            "TriggerAction",
            "TriggerActions",
            "TriggerAsset",
            "ActionUpdateQuestEntry",
            "TrackQuestEntry",
            "DeleteQuestEntry",
            "LinkedQuestEntry",
            "QuestSummary",
            "QuestTrackerEntries",
            "QuestTrackerStyle",
            "VisibleInQuestTracker",
            "LinkObjectLifetimeToStoryline",
            "LinkEffectLifetimeToStoryline",
            "ConditionDoesQuestComponentExist",
            "QuestObject",
            "DiplomacyReasonQuestCondition",
        ),
        lua=(r"Quest", r"Storyline", r"StoryLine"),
        kinds=(
            "quest-storyline",
            "quest-entry",
            "quest-trigger",
            "quest-trigger-level",
            "quest-pool",
            "quest-infolayer",
        ),
        facts=(
            "One system runs tutorials, side quests, contracts, governor decisions, the campaign and the unlock routes: a"
            " graph of quest components. Its root is a StoryLine (a start connector, a pre-condition list that must hold"
            " to start, StorylineVariables), the nodes are QuestLine, Sequence, Decision, Function, Objective and the"
            " objective components, each handing over to the next through a QuestComponentConnector.",
            "A QuestEntry is one tracked quest of the quest tracker (name, icon, tracker style, province); a sequence or an"
            " objective updates, tracks or deletes it by its GUID (ActionUpdateQuestEntry, TrackQuestEntry,"
            " DeleteQuestEntry).",
            "A QuestPool lists story lines (StoryLines) behind pre-conditions; a Trigger asset (Trigger, TriggerQuest,"
            " TriggerIntermediateLevel) has a TriggerSetup of conditions and TriggerActions, and an action starts a story"
            " line (ActionStartStoryline) or unlocks a feature; achievements and feature unlocks use the same trigger"
            " block.",
            "A quest object (QuestObject) is the block of the props, units and markers that a quest places or asks for"
            " (QuestObjectGeneric, the quest lighthouses, the collectibles).",
            "A diplomacy reason can be conditioned on a quest (DiplomacyReasonQuestCondition, 591 reasons).",
        ),
    ),
    SSystem(
        "quest-objectives",
        "quests",
        "Quest objectives: the components a quest asks the player to complete (deliver, go to, destroy, pick up, select, "
        "hold a status, set a religion), their conditions, rewards, starters and interaction windows",
        features=(
            SSelector("Objective"),
            SSelector("DeliveryObjectiveComponent"),
            SSelector("GoToObjectiveComponent"),
            SSelector("DestroyObjectiveComponent"),
            SSelector("PickUpObjectiveComponent"),
            SSelector("SelectObjectiveComponent"),
            SSelector("StatusQuoObjectiveComponent"),
            SSelector("ReligionObjectiveComponent"),
            SSelector("Starter"),
            SSelector("QuestInteractionWindow"),
        ),
        tags=(
            "ConditionQuestObjective",
            "ConditionQuestDelivery",
            "ConditionQuestGoTo",
            "ConditionQuestDestroy",
            "ConditionQuestSelectObject",
            "ConditionQuestStatusQuo",
            "ConditionQuestSustainable",
            "ConditionQuestEscort",
            "ConditionQuestFakeObjective",
            "ConditionQuestStarterObject",
            "ConditionQuestStarterRequest",
            "ConditionQuestNeedCategoryFulfillment",
            "ConditionQuestTutorial",
            "ConditionObjectiveSignsAndFeedback",
            "ConditionTutorialInteraction",
            "Reward",
            "RewardList",
            "RewardAssets",
            "ObjectiveTextHeadline",
            "ObjectiveTextFull",
            "ObjectiveTextStep",
            "ObjectiveTextDisplay",
            "ObjectiveTimeLimit",
            "ObjectiveScaling",
            "ObjectiveQuestTrackerIcon",
            "QuestEntryObjectivePriority",
            "QuestEntryObjectiveOperator",
            "RequiredTrackedQuestEntries",
            "StarterObjectConfig",
            "StarterObjectObject",
            "StarterObjectDockingPlace",
            "StarterInteractionWindow",
            "StarterTimeLimit",
            "NotificationOnStarterSelection",
            "DeliveryInteractionWindow",
            "ExecutionPlaceInteractionWindow",
            "ShowObjectiveText",
            "InteractionFlow",
            "ActionEndQuestObjective",
            "ObjectiveComponent",
            "ObjectiveOutput",
            "UseProcessingParticipantAsOwner",
            "ObjectsBehaviour",
        ),
        lua=(r"ConditionQuest", r"QuestInteraction", r"Objective", r"Starter", r"NewQuest"),
        kinds=(
            "quest-objective-goto",
            "quest-objective-pickup",
            "quest-objective-delivery",
            "quest-objective-destroy",
        ),
        facts=(
            "An objective is an Objective asset (1,424, a generic one with the conditions inline) or one of seven"
            " components of its own template (delivery, go to, destroy, pick up, select, status quo, religion); all carry"
            " the Objective block (the condition of the objective, its texts, its time limit and warning time, its"
            " tracker icon) and a Reward block.",
            "The condition is one of the ConditionQuest... blocks (delivery, go to, destroy, escort, select an object,"
            " status quo, sustainable, need-category fulfillment, a tutorial interaction); the objective is finished when"
            " its condition holds and a sequence's ActionEndQuestObjective ends one from outside.",
            "A Starter asset (222) is a quest component that offers a quest from an object or a docking place"
            " (StarterObjectConfig: the object, a time limit, a notification when selected, or a governor request) and"
            " hands over by its accept, decline and time-out outputs; a QuestInteractionWindow (337) is the window of the"
            " starter, of a delivery and of a place of execution: a headline, a description and the portrait (a narrative"
            " character, a trader or an emperor).",
            "The reward of an objective is its Reward block: RewardAssets (a list of goods, quest items, items and an"
            " amount) and a DistributionNotification (the character notification that hands it over, with its reward"
            " list); an achievement set has its own Rewards list.",
        ),
    ),
    SSystem(
        "quest-sequences",
        "quests",
        "Quest sequences: the timed steps (a cue, a camera, a speech, a character notification, an action) of a story "
        "line, and the narrative sequence scene that plays them",
        features=(
            SSelector("Sequence"),
            SSelector("SequenceCharNotif"),
            SSelector("SequenceSpeechBubble"),
            SSelector("CameraSequence"),
            SSelector("DummySequenceAsset"),
        ),
        ui_features=(SSelector("NarrativeSequenceScene"),),
        tags=(
            "SequenceActions",
            "ActionStartNarrativeSequence",
            "IsFollowUpNarrativeSequence",
            "AutoOpenNarrativeSequenceCampaignOnly",
            "LeftPortraitParticipant",
            "RightPortraitParticipant",
            "RightParticipantIsTalking",
            "SequenceAsset",
            "QuestCategory",
            "QuestTrackerVisibility",
            "ActionChangeParticipant",
            "ActionDiscoverParticipant",
            "ActionTriggerParticipantMessage",
            "NewOwnerParticipant",
            "SetVisualOwnerParticipant",
            "UseQuestParticipantAsTargetParticipant",
            "QuestComponentResultObjects",
            "ItemContainerObjects",
        ),
        lua=(r"NarrativeSequence", r"CameraSequence"),
        kinds=("sequence-sequence", "sequence-speech-bubble"),
        facts=(
            "A sequence is a quest component whose SequenceActions are a list of actions run in order (7,772 Sequence"
            " assets): start a narrative sequence, a notification, update or delete a quest entry, end an objective,"
            " change or discover a participant, set an object's owner, add goods to a container.",
            "SequenceCharNotif is the sequence that shows a character notification (a portrait, a line, the voice);"
            " SequenceSpeechBubble puts a bubble over an object; a narrative sequence is the full-screen dialog with a left"
            " and a right portrait (Left/RightPortraitParticipant) and the line each speaks.",
            "A sequence can link the life of the objects and effects it makes to its story line"
            " (LinkObjectLifetimeToStoryline, LinkEffectLifetimeToStoryline), so they go when the quest ends.",
        ),
    ),
    SSystem(
        "notifications",
        "quests",
        "Notifications: the messages the game shows (character, main, side, major banners, on-screen text), their types, "
        "tones, topics and archive, and who raises them",
        features=(
            SSelector("Notification"),
            SSelector("NotificationConfiguration"),
            SSelector("NotificationFilter"),
            SSelector("RuinNotificationFeature"),
        ),
        ui_features=(
            SSelector("NotificationsScene"),
            SSelector("SideNotificationsArchiveScene"),
            SSelector("OnlineNotificationScene"),
            SSelector("NeedsUnlockNotificationScene"),
        ),
        tags=(
            "BaseNotification",
            "NotificationType",
            "NotificationTopic",
            "NotificationTone",
            "NotificationPriority",
            "NotificationText",
            "NotificationSubtitle",
            "NotificationSideTitle",
            "NotificationAudioAsset",
            "NotificationBlockingTime",
            "NotificationQueueTimeoutOverwrite",
            "NotificationChain",
            "SideNotification",
            "CharacterNotification",
            "CharacterNotificationTrigger",
            "CharacterNotificationOnDecisionTaken",
            "ActionNotification",
            "MainNotification",
            "DistributionNotification",
            "InitNotificationSilent",
            "OutOfRangeNotification",
            "UnlockNotification",
            "AccountUnlockNotification",
            "ParticipantMessages",
        ),
        lua=(r"Notification", r"MajorNotification", r"CharacterNotification"),
        kinds=("notification",),
        facts=(
            "A notification is a Notification asset (460) whose NotificationType is a nested template that names its sort"
            " (side 136, character 33, major 21, main 2, on-screen 1, campaign 1) and carries the BaseNotification block:"
            " text, topic, tone (positive, negative, celebration, critical), priority, group and audio.",
            "One configuration asset (NotificationConfiguration) holds the display settings per type; NotificationFilter"
            " (21 assets with a text) are the filters of the archive; NotificationBlockingTime keeps a group of"
            " notifications from repeating inside a time.",
            "Who raises one: a sequence action (ActionNotification), a trigger's actions, an incident (InitNotificationSilent,"
            " OutOfRangeNotification), a decision's CharacterNotificationTrigger and a participant's message list"
            " (ParticipantMessages); a character notification has a portrait and a voice.",
            "A feature unlock or an account unlock shows its own notification block (UnlockNotification,"
            " AccountUnlockNotification).",
        ),
    ),
)
