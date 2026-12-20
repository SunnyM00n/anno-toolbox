"""The event kinds of 2205's asset sheet: the objects of an event session, and the sessions and sectors it runs on."""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "events"

KINDS = (
    kind(
        "event-object",
        AREA,
        "an object of an event session: a quest object, a spawner, a seizable point, a resource",
        "EventQuestObject",
        "EventQuestObjectWalker",
        "OneTimeSpawner",
        "Seizable",
        "SeizableSpawnpoint",
        "FollowSplineEventObject",
        "ManaResource",
    ),
    kind(
        "event-stationary",
        AREA,
        "a stationary object of an event session: destructible, indestructible, spawning, exploding",
        "StationaryDestructible",
        "StationaryExplosiveBarrel",
        "StationaryIndestructible",
        "StationarySpawner",
        "StationarySuppressed",
        "StaticEventBlockingObject",
    ),
    kind(
        "event-session",
        AREA,
        "an event session, its difficulties, its sector and its blocking parameters",
        "SessionEvent",
        "SessionEventDifficluty",
        "EventSector",
        "BlockingParameters",
    ),
)
