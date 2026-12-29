"""The event sessions of 2205's reference sheet: short military sessions a player provokes from an event sector.

An event session is a map of its own with its own units, quests, win conditions and rewards, started from a sector of
Earth or the arctic (docs/reference/asset-patterns.md, "Anno 2205"). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "event-sessions",
        "events",
        "Event sessions: the sector that offers them, the session per difficulty, the win conditions and rewards, the"
        " quests and the objects that live only in them",
        features=(
            SSelector("EventSector"),
            SSelector("SessionEvent"),
            SSelector("SessionEventDifficluty"),
            SSelector("EventQuest"),
            SSelector("EventQuestOptional"),
            SSelector("EventQuestObject"),
            SSelector("EventQuestObjectWalker"),
            SSelector("EventCollectableQuestObject"),
            SSelector("EventCollectablePicturePuzzle"),
            SSelector("EventCollectablePicturePuzzleFeedback"),
            SSelector("EventDraggableQuestObject"),
            SSelector("StationaryAttacker"),
            SSelector("StationaryBoss"),
            SSelector("StationaryDestructible"),
            SSelector("StationaryExplosiveBarrel"),
            SSelector("StationaryIndestructible"),
            SSelector("StationarySpawner"),
            SSelector("StationarySuppressed"),
        ),
        ui_features=(
            SSelector("InfoTip", "(?i)event"),
            SSelector("NotificationConfiguration", "(?i)event"),
        ),
        tags=(
            "EventSession",
            "EventSessionDifficulty",
            "EventSessionPool",
            "EventSessionPoolCooldown",
            "EventSessionProvokeCosts",
            "EventQuestPool",
            "EventWinConditions",
            "EventSessionBlocker",
            "EventObject",
            "PossibleRewards",
            "StarterQuest",
            "StarterNotificationDelay",
            "ReminderInterval",
            "TriggerQuest",
            "BriefingFrameImage",
            "=ActionQueueEventSession",
            "=ConditionEventSessionUnitCounter",
            "=ActionWinGame",
            "=ActionLoseGame",
            "=EventSessionWon",
            "=ObjectDestroyed",
            "=ObjectSeized",
            "=EnemyStructure",
            "=DestructibleStructure",
        ),
        movies=(r"EventBriefing|EventDebriefing|EventTimer|EventVehicleBar|EventObjectmenuPlayerVehicle",),
        kinds=(
            "session-sector",
            "event-session",
            "event-object",
            "event-stationary",
            "quest-event",
            "quest-pool",
            "questobject-collectable",
        ),
        facts=(
            "An event session is offered by an event sector (EventSector, 2: Earth and the arctic): its EventSessionPool"
            " lists the sessions (5 entries between the two), a cooldown between them (12 and 15 minutes) and a price to"
            " provoke one (75,000 and 125,000); each entry names a starter quest and a starter notification with a delay,"
            " and a reminder interval for a session left open.",
            "A session comes in three difficulties: SessionEventDifficluty (7, so spelled) names an Easy, a Medium and a"
            " Hard session, and each is a SessionEvent asset (20 in all: a map file, a region, its islands,"
            " a description, a minimap icon and a briefing, a win and a lose image). One is the tutorial (IsTutorial)"
            " and a win unlocks the next (NextUnlock).",
            "The pool of an event session's quests is EventQuestPool; a session's TriggerQuest is the 'Triggerquest' that"
            " starts it (EventQuest, 28). The quests inside are EventQuestOptional (360: one per story beat in a low,"
            " medium and high version).",
            "The win and lose conditions are a tree of triggers (EventWinConditions: an AutoCreateTrigger whose sub"
            " triggers are a counter of destroyed or seized objects, ObjectDestroyed 13 and ObjectSeized 6, or a count of"
            " the session's units) with the actions ActionWinGame (19), ActionLoseGame (16), a voice playback with"
            " subtitles (26) and a script file of the session (13).",
            "The story starts sessions too: a quest action (ActionQueueEventSession, in the start, end or win actions of 12"
            " quests: main quests 9, counter measure quests 2, one other) queues a session from a pool, and quests and"
            " achievements count the sessions won.",
            "The rewards are a list (PossibleRewards, 39 entries of a goods or item asset and an amount, five assets in"
            " all), and achievements count the sessions won (the player counter EventSessionWon, 20 conditions).",
            "The objects that live only in these sessions all carry EventObject: collectable and draggable quest objects"
            " (15 and 3), walkers (7), picture-puzzle collectables (20 and 2), 2 quest givers, and the stationary objects"
            " (turrets and towers 5, spawners 10, destructible structures 11, indestructible ones 11, sea mines 2, a boss"
            " 1, a suppressed one 1). The stationary ones carry EventSessionBlocker and an ObjectCategory"
            " (EnemyStructure, DestructibleStructure).",
            "The data holds no rule for how a session is chosen from the pool, or what provoking does besides charging"
            " the price; both are the engine's.",
        ),
    ),
)
