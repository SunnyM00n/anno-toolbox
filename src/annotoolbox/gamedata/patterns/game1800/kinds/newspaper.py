"""The newspaper kinds of 1800's asset sheet: the articles, their pictures and the trackers that write them
(docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "newspaper"

KINDS = (
    kind(
        "newspaper-article",
        AREA,
        "an article, a special edition and the lists that choose them",
        "NewspaperArticle",
        "NewspaperSpecialEditionArticle",
        "NewsArticleList",
        "NeedsSatisfactionNews",
    ),
    kind(
        "newspaper-image",
        AREA,
        "a picture and an effect icon of the newspaper",
        "NewspaperImage",
        "NewspaperEffectIcon",
    ),
    kind(
        "newspaper-tracker",
        AREA,
        "a tracker that watches the game and gives the newspaper its news",
        "CityAttractivenessNewsTracker",
        "DiplomacyNewsTracker",
        "HostileTakeoverNewsTracker",
        "IncidentNewsTracker",
        "IncomeBalanceNewsTracker",
        "IslandSettledNewsTracker",
        "MilitaryNewsTracker",
        "MonumentNewsTracker",
        "NeedSatisfactionNewsTracker",
        "ObjectBuildNewsTracker",
        "OverallSatisfactionNewsTracker",
        "QuestNewsTracker",
        "ShipBuiltNewsTracker",
        "UnlockNewsTracker",
        "WorkforceNewsTracker",
        "WorkforceSliderNewsTracker",
    ),
    kind(
        "newspaper-config",
        AREA,
        "the newspaper's balancing and its scenes",
        "NewspaperBalancing",
        "NewspaperScene",
        "NewspaperConsoleScene",
    ),
)
