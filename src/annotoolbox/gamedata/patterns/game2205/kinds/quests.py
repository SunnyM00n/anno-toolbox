"""The quest kinds of 2205's asset sheet: the main story, the optional and event quests, the story lines of a session.

Every quest is a ``Quest`` block with a pre-condition list and a reward on its own template per family; the pools select
quests and rewards for a region or a third party (docs/reference/asset-patterns.md, "Anno 2205").
"""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "quests"

KINDS = (
    kind("quest-main", AREA, "a quest of the main story", "MainQuest"),
    kind(
        "quest-optional",
        AREA,
        "an optional quest, and the ones an event session offers",
        "OptionalQuest",
        "EventQuestOptional",
    ),
    kind("quest-event", AREA, "a quest of an event session", "EventQuest"),
    kind("quest-session-story", AREA, "a quest of a session's story line", "SessionStoryQuest"),
    kind("quest-session-story-line", AREA, "the story line of a session", "SessionStoryQuestLine"),
    kind("quest-counter-measure", AREA, "a counter-measure quest against an attack", "CounterMeasureQuest"),
    kind(
        "quest-dominance",
        AREA,
        "a quest of the dominance contest, for a competitor or the player",
        "DominanceQuestCompetitor",
        "DominanceQuestPlayer",
    ),
    kind(
        "quest-other",
        AREA,
        "a generic quest, an exploration, a pick-up, a tutorial or a message quest",
        "Quest",
        "ExplorationQuest",
        "PickUpQuest",
        "TutorialQuest",
        "MetaQuest",
    ),
    kind(
        "quest-pool",
        AREA,
        "a pool that picks quests (a region's, a third party's)",
        "QuestPool",
        "QuestPool_ThirdParty",
    ),
    kind(
        "quest-reward-pool",
        AREA,
        "a pool of rewards",
        "RewardPool",
        "RegionRewardPool",
    ),
    kind("quest-object-pool", AREA, "a pool of objects a quest spawns", "ObjectPool", "AssetPool"),
)
