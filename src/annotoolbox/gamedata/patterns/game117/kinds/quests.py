"""The quest, notification, text and icon kinds of the asset reference sheet.

The kinds are the story lines and their entries, the objectives, the triggers, the notifications of the news and mail
messages, the text pools and the icons (docs/reference/asset-patterns.md, "Quests"). 117's retired assets (names that
say DEPRECATED or OUTDATED) are left out of every pattern.
"""

from __future__ import annotations

from ..patternkind117 import SKind, SSelector

AREA = "quests"
LIVE = r"^(?!.*(DEPRECATED|OUTDATED))"

KINDS = (
    SKind(
        "quest-storyline",
        AREA,
        "a story line: the quest's chain of entries",
        (SSelector("StoryLine", LIVE),),
    ),
    SKind(
        "quest-entry",
        AREA,
        "a quest entry: one quest of a story line",
        (SSelector("QuestEntry", LIVE),),
    ),
    SKind(
        "quest-objective-goto",
        AREA,
        "a go-to objective",
        (SSelector("GoToObjectiveComponent", LIVE),),
    ),
    SKind(
        "quest-objective-pickup",
        AREA,
        "a pick-up objective",
        (SSelector("PickUpObjectiveComponent", LIVE),),
    ),
    SKind(
        "quest-objective-delivery",
        AREA,
        "a delivery objective",
        (SSelector("DeliveryObjectiveComponent", LIVE),),
    ),
    SKind(
        "quest-objective-destroy",
        AREA,
        "a destroy objective",
        (SSelector("DestroyObjectiveComponent", LIVE),),
    ),
    SKind(
        "quest-trigger-level",
        AREA,
        "a trigger that fires on a population level or a stock",
        (SSelector("TriggerIntermediateLevel", LIVE),),
    ),
    SKind(
        "quest-trigger",
        AREA,
        "a trigger that offers a quest",
        (SSelector("Trigger", LIVE),),
    ),
    SKind(
        "quest-reward-pool",
        AREA,
        "a pool of rewards",
        (SSelector("RewardPool", LIVE),),
    ),
    SKind(
        "quest-pool",
        AREA,
        "a pool of quests a trigger draws from",
        (SSelector("QuestPool", LIVE),),
    ),
    SKind(
        "quest-infolayer",
        AREA,
        "an info layer icon (the symbol the map shows over an object)",
        (SSelector("InfoLayerIcon", LIVE),),
    ),
    SKind(
        "notification",
        AREA,
        "a notification: the news, the mail and the alerts (a deposit running out)",
        (SSelector("Notification", LIVE),),
    ),
    SKind(
        "text-pool",
        AREA,
        "a pool of voice lines: those of the messages and of the characters (traders, leaders)",
        (SSelector("TextPool", LIVE),),
    ),
    SKind(
        "icon",
        AREA,
        "an icon: the pictures of the news messages and the construction menu, quest log and monument icons",
        (SSelector("Icon", LIVE),),
    ),
)
