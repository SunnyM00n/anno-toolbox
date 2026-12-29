"""The meta game system of 2070's reference sheet: the profile, the achievements, the daily missions, the world events and the shop.

What sits around a game and not in it: ``Achievement`` and ``AchievementLevel`` assets count player, profile, feature, quest, asset
and product counters; the profile's portraits, titles, colors, icons and start ships are ``Reward`` blocks; the daily missions are
quests with a ``MetaGameQuest`` block; a world event is a chapter of three missions with worldwide progress levels. The balancing
holds the mission ranking and the daily reputation. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

TEMPLATES = (
    "Achievement",
    "AchievementLevel",
    "Survey",
    "SurveyAchievement",
    "ShopItem",
    "UplayCredits",
    "ProfilePortrait",
    "ProfileTitle",
    "ProfileColor",
    "ProfileIcon",
    "ProfileStartShip",
    "MetaGameWareQuest",
    "MetaGameRecoveryQuest",
    "MetaGameTreasureHuntQuest",
    "DataLogEntry",
    "WorldEventChapter",
    "WorldEventMission",
    "ContinuousMission",
    "ConquestChapter",
    "ConquestChapterQuest",
    "ConquestScore",
)
DATASETS = (
    "AchievementCategoryText|AchievementCondition|AchievementLevel|AchievementLevelType|AchievementType|ProfileCounter"
    "|ProfileReward|TitleCategory|MetaGameTransferablePermission|ConquestMissionType|ConquestSessionStates|ConquestTeam"
    "|DossierMail|DataLogType|PotentialHonour|PlayerStatsLayer|PlayerStatsType|StatisticMenuPage|MissionType"
    "|MissionAvailabilityState"
)

SYSTEMS = (
    SSystem(
        "meta-game",
        "metagame",
        "Meta game: the achievements and their counters, the profile's portraits, titles and colors, the surveys, the shop,"
        " the daily missions, the world events with their worldwide progress and the conquest chapters",
        features=(
            *(SSelector(name) for name in TEMPLATES),
            SSelector(
                "DefaultValues",
                "^(questconfig:(MetaGameQuest|Achievement|AchievementSettings|ObjectNameAchievement)/|ai:MetaGame/"
                "|game:(Balancing/(DailyQuestReputation|MissionRanking|ContinuousMissions|PaidContent)$"
                "|ProfilePortrait/|Mission/|MissionBriefing/)|features:Item/MetaGameTransferable$)",
            ),
            SSelector("DataSetItem", f"^({DATASETS})/"),
        ),
        tags=(
            "MetaGameQuest",
            "FactionReward",
            "MetaGame",
            "Reputation",
            "ReputationPoints",
            "GainReputation",
            "LeaderBoards",
            "UPlayPoints",
            "RequiresActivation",
            "AchievementPlayerCounter",
            "AchievementProfileCounter",
            "AchievementFeatureCounter",
            "AchievementQuestCounter",
            "AchievementAssetCounter",
            "AchievementProductCounter",
            "AchievementDependency",
            "AchievementSettings",
            "SurveyID",
            "WorldEvent",
            "MetaGameTransferable",
            "ProfilePicture",
            "ProfileThirdParty",
            "ConquestSession",
            "DailyQuestReputation",
            "MissionRanking",
        ),
        kinds=(
            "meta-profile",
            "meta-achievement",
            "meta-survey",
            "meta-shop",
            "meta-daily-mission",
            "quest-mission",
            "quest-chapter",
            "quest-mail",
            "ai-faction",
        ),
        facts=(
            "261 Achievement assets and 257 AchievementLevel assets, none with a name (the GUID is the identity): 120"
            " achievements list levels (111 list two, 9 list four) and the other 141 hold their counter themselves;"
            " the counters are AchievementPlayerCounter (270 assets), AssetCounter (82), ProfileCounter (49),"
            " FeatureCounter (43), ProductCounter (29) and QuestCounter (24, achievements only).",
            "AchievementSettings holds the Description and FinishedText texts and, for 123 achievements, an AchievementType"
            " (70 Hidden, 53 Expert); 55 assets name an AchievementDependency: 51 the shop item Addon (1123250), 2 the guid"
            " 7001014 and 2 the guid 7001015.",
            "A profile choice is an asset with a Reward block (Description, PreviewPicture, Flags, Category, UPlayPoints,"
            " RequiresActivation): 28 ProfilePortrait, 40 ProfileTitle, 18 ProfileColor, 3 ProfileIcon and 2"
            " ProfileStartShip assets, and 2 CharacterColor assets for the quest residents and the global enemy; a portrait"
            " names a character profile (ProfileThirdParty) and its icon (ProfileIconGUID).",
            "The shop and the credits: 5 ShopItem assets (the add-on package, the conquest chapter and three imports for"
            " Eco, Tycoon and Tech) and 4 UplayCredits assets holding UPlayPoints 10, 20, 30 and 40; three more assets"
            " (a portrait, a scenario mission and a global upgrade) carry a negative UPlayPoints (-20, -30, -40).",
            "55 daily missions are quests with a MetaGameQuest block (five story texts: Tech, Eco, Tycoon, info and"
            " story) and an empty FactionReward block: 28 MetaGameWareQuest (15 GetWares at the Ark, 13 ShipAccident), 15"
            " MetaGameRecoveryQuest and 12 MetaGameTreasureHuntQuest; the balancing sets DailyQuestReputation to 50.",
            "65 Survey assets are quests whose only filled block is Survey/SurveyID, plus one SurveyAchievement; no asset"
            " holds the survey's questions or answers.",
            "5 WorldEventChapter assets hold three missions, four mails (InitialMail, ReminderMail, ProgressMail,"
            " ConclusionMail), the factions that gain reputation and four worldwide Levels (Threshold and ReputationGain 50,"
            " 100, 150, 200): 25000, 50000, 75000, 100000 for the first event, 25000, 75000, 150000, 300000 for the others.",
            "16 WorldEventMission assets: 15 in three difficulty steps per event (WorldEventMission/Points 1, 5 and 10;"
            " Mission/Reputation 50, 150 and 300) and one without points; 42 missions of three templates"
            " (ScenarioMission 16, WorldEventMission 15, CampaignMission 11) hold ReputationPoints and 30 assets of four"
            " templates hold LeaderBoards.",
            "The balancing holds MissionRanking (23 factors, such as Credits 0.05 and KilledProfiles 7500), the three"
            " ContinuousMissions (Easy, Medium, Hard), the two PaidContent packages and DailyQuestReputation; 317 items"
            " of five templates carry MetaGameTransferable set to Unique (the dataset has 3 permissions).",
            "Conquest mode is data too: 31 ConquestChapter assets hold a ConquestSession (teams, durations in hours,"
            " ConquestMissions), 1 ConquestChapterQuest and 2 ConquestScore assets (TestScore, TestScore2) hold LevelSteps.",
            "No asset holds the world's progress, the rotation of the events, the day's draw of the daily mission, the"
            " player's career or the ranks: the data has the tables and the thresholds, the online side's numbers are not"
            " in any file.",
        ),
    ),
)
