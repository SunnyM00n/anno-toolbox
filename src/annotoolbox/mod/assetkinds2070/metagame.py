"""The meta game kinds of 2070's asset sheet: the profile, the achievements, the shop and the daily missions.

What sits around a game and not in it: the profile's portraits and titles, the achievements and surveys, the shop and the
credits, the daily missions of the online side (docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "metagame"

KINDS = (
    kind(
        "meta-profile",
        AREA,
        "a picture, title or color of the player's profile",
        "ProfilePortrait",
        "ProfileTitle",
        "ProfileColor",
        "ProfileIcon",
        "CharacterColor",
        "ProfileStartShip",
    ),
    kind("meta-achievement", AREA, "an achievement and its levels", "Achievement", "AchievementLevel"),
    kind("meta-survey", AREA, "a survey of the online side", "Survey", "SurveyAchievement"),
    kind("meta-shop", AREA, "the shop's items and the credits", "ShopItem", "UplayCredits"),
    kind(
        "meta-daily-mission",
        AREA,
        "a daily mission of the meta game",
        "MetaGameWareQuest",
        "MetaGameRecoveryQuest",
        "MetaGameTreasureHuntQuest",
    ),
    kind("meta-cost", AREA, "a cost a mission or the meta game takes", "MiscCost", "ConquestScore"),
)
