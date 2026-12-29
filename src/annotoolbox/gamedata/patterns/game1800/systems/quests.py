"""The quest system the games share: the quests with their objectives, rewards and conditions, the pools, the
tutorial and the objects the quests place, with the collectables and picture puzzles
(docs/system-patterns-1800.md, "The shared systems"). Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "quests",
        "quests",
        "Quests: a quest as one asset with its objectives, rewards and conditions, the pools and lines, the tutorial, the"
        " objects a quest places and the collectables",
        features=(
            SSelector("Quest"),
            SSelector("TutorialQuest"),
            SSelector("TriggerQuest"),
            SSelector("Trigger"),
            SSelector("QuestPool"),
            SSelector("QuestLine"),
            SSelector("RewardPool"),
            SSelector("RewardItemPool"),
            SSelector("TextPool"),
            SSelector("A7_QuestSelectObject"),
            SSelector("A7_QuestDeliveryObject"),
            SSelector("A7_QuestPickupObject"),
            SSelector("A7_QuestStatusQuo"),
            SSelector("A7_QuestDecision"),
            SSelector("A7_QuestDestroyObjects"),
            SSelector("A7_QuestEscortObject"),
            SSelector("QuestObject"),
            SSelector("VisualQuestSessionObject"),
            SSelector("CollectablePicturePuzzle"),
            SSelector("PositionMarker"),
            SSelector("Collectable"),
            SSelector("CollectablePicturePuzzleWithPropRemoval"),
        ),
        ui_features=(SSelector("QuestBookScene"), SSelector("QuestTracker")),
        tags=(
            "TriggerSetup",
            "PreConditionList",
            "Objectives",
            "Reward",
            "QuestGiver",
            "QuestPool",
            "Decision",
            "QuestTimeLimit",
        ),
        kinds=(
            "quest-quest",
            "quest-trigger",
            "quest-decision",
            "quest-delivery",
            "quest-object",
            "quest-reward",
            "quest-sea",
            "quest-state",
            "quest-tutorial",
            "quest-objective-other",
        ),
        facts=(
            "A quest is one asset (Quest, TutorialQuest or a TriggerQuest) that holds its trigger setup, its objectives, its"
            " reward and its giver.",
            "The objectives are templates of their own (A7_Quest...: select, deliver and pick up an object, escort, decide,"
            " destroy, keep a status), the rewards come from pools (RewardPool, RewardItemPool, AssetPool) and the texts of a"
            " quest from a text pool.",
            "The objects a quest places on the map (QuestObject, VisualQuestSessionObject) and the collectables and picture"
            " puzzles (CollectablePicturePuzzle, 227; PositionMarker, 225; Collectable, 94) belong to the quests that use them.",
        ),
    ),
)
