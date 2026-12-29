"""The newspaper system of 1800's reference sheet: the articles and their pictures, the trackers that watch the game,
the balancing and the scenes. 1800 only (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

TRACKERS = (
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
)

SYSTEMS = (
    SSystem(
        "newspaper",
        "newspaper",
        "Newspaper: the balancing, the articles and special editions, their pictures and effect icons, the needs "
        "satisfaction news, the trackers and the article list, and what quests and incidents say to it",
        features=(
            SSelector("NewspaperBalancing"),
            SSelector("NewsArticleList"),
            SSelector("NewspaperArticle"),
            SSelector("NewspaperSpecialEditionArticle"),
            SSelector("NewspaperImage"),
            SSelector("NewspaperEffectIcon"),
            SSelector("NeedsSatisfactionNews"),
            *(SSelector(template) for template in TRACKERS),
        ),
        ui_features=(SSelector("NewspaperScene"), SSelector("NewspaperConsoleScene")),
        tags=(
            "NewsTrackerBase",
            "NewsTrackerType",
            "NewsTrackerScope",
            "NewsPriority",
            "TriggerSetup",
            "ArticleEffects",
            "NewspaperUpgrade",
            "NewspaperArticleModifier",
            "NewspaperIntervalConfig",
            "ArticlesPerNewspaper",
            "PropagandaEffects",
            "CategoryDebuffs",
            "SatisfactionArticle",
            "AppearInNewspaperArticle",
            "OpenNewspaperType",
            "OpenNewspaperUI",
            "OnPhotographySuccessNewspaperAction",
            "ActionForceNewspaper",
            "ConditionNewspaperPublished",
            "NewspaperArticleIncidentStart",
            "NewspaperArticleIncidentSolved",
            "NewspaperEffectFactor",
            "NewspaperPublishedWithPropaganda",
            "NewspaperArticlePublished",
            "NewspaperPropaganda",
            "KontorLostArticle",
        ),
        kinds=("newspaper-article", "newspaper-image", "newspaper-tracker", "newspaper-config", "incident-config"),
        facts=(
            "An article is an asset (NewspaperArticle, 355, plus 84 special editions) with a headline and subline, a picture, a"
            " category, a priority (NewsPriority), an effect with a strength, a rating, an influence cost and a Trigger and"
            " TriggerSetup block that says when it is written; some need a participant, a town or an object as context.",
            "The newspaper is published on an interval that falls with the progress level (NewspaperBalancing: the interval per"
            " level, the number of articles per paper, the longest delay), articles can be saved for the next paper, and"
            " category debuffs lower the priority of a second article of one category.",
            "Effects: an article can carry an effect (ArticleEffect and ArticleEffects: 82 effect icons), and replacing articles"
            " continuously is propaganda (PropagandaEffects, a strength score per effect strength); influence titles and"
            " buffs change the newspaper (NewspaperUpgrade, 48; NewspaperArticleModifier).",
            "Writers: 16 trackers (NewsTrackerBase with a type and a scope) watch the game (the island settled, an object built,"
            " the workforce, the incidents, the military, the monuments, the income, the quests, an unlock, the diplomacy, the"
            " hostile takeover) and raise an article; the needs satisfaction news (41) holds a need, a tracking duration and a"
            " satisfaction window; the article list names the single articles of the expedition, visitor, ship trade, victory and"
            " takeover events; the incident communication names ten articles per incident.",
            "Quests and the interface: quests and triggers open the newspaper and set a photography success action (3,739"
            " assets carry the action field, 52 name an article); the scene (and its console twin) show the paper, the archive"
            " and the editing of the next edition.",
        ),
    ),
)
