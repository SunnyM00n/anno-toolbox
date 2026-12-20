"""The quest object kinds of 2205's asset sheet: what a quest puts on the map to collect, drag, destroy, scan or build."""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "questobjects"

KINDS = (
    kind(
        "questobject-visual",
        AREA,
        "a visible quest object, its generator and the hidden and walking ones",
        "VisualQuestObject",
        "VisualQuestObjectGenerator",
        "QuestObject",
        "QuestObjectWalker",
        "QuestObjectFeedback",
        "HiddenQuestObject",
        "WalkingQuestObject",
        "PointOfInterestVehicle",
        "QuestBeacon",
    ),
    kind(
        "questobject-collectable",
        AREA,
        "an object to collect, a picture puzzle piece included",
        "Collectable",
        "CollectableQuestObject",
        "CollectablePicturePuzzle",
        "EventCollectablePicturePuzzle",
        "EventCollectablePicturePuzzleFeedback",
        "EventCollectableQuestObject",
        "QuestPPCollectableMovingObject",
    ),
    kind(
        "questobject-draggable",
        AREA,
        "an object to drag, with or without attack",
        "DraggableQuestObject",
        "DraggableThirdPartyQuestObject",
        "DraggableAttacker",
        "DraggableTracker",
        "AttackableDraggableQuestObject",
        "EventDraggableQuestObject",
    ),
    kind(
        "questobject-destructible",
        AREA,
        "an object to destroy, standing or walking, with or without attack",
        "DestructibleQuestObject",
        "DestructibleQuestObjectWalker",
        "DestructibleAttackerQuestObject",
        "DestructibleAttackerQuestObjectWalker",
    ),
    kind(
        "questobject-project",
        AREA,
        "a project the player builds for a quest: a pick-up, a balance, an ornament, and their ghosts",
        "PickupProject",
        "PickupProjectGhost",
        "BalanceProject",
        "BalanceProjectGhost",
        "OrnamentalProject",
        "OrnamentalProjectGhost",
    ),
    kind("questobject-scanner", AREA, "a scanner vehicle", "Scanner"),
)
