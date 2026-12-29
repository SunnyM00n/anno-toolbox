"""The quests system of 2070's reference sheet: the quest frame, its families, the rewards, the missions and chapters and the mails.

A quest is an asset of one of about 90 templates that share one frame of blocks (``Quest``, ``QuestText``, ``QuestMessages``,
``Preconditions``, ``WinConditions``, ``Execution``, ``Reward``) and add a family block (``GetWares``, ``TradingRace``,
``CatchShip`` ...); the characters list the quest groups they give, the ``questconfig`` balancing holds the schedule and the
rewards, and a mission or chapter strings quests and levels together. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

# The templates of the quest kinds of gamedata/patterns/game2070/kinds/quests.py that the install holds, plus the quest item.
TEMPLATES = (
    "CampaignMission",
    "CastawayQuest",
    "ChallengeMission",
    "Chapter",
    "ChapterContainer",
    "ConquestChapter",
    "ConquestChapterQuest",
    "ContinuousMission",
    "CreateBuildingsQuest",
    "CreateBuildingsReactionNegative",
    "CreateBuildingsReactionPositive",
    "DecisionQuestFailBaseQuest",
    "DecisionQuestFindPerson",
    "DecisionQuestFlotsam",
    "DecisionQuestLightTracking",
    "DecisionQuestMapQuest",
    "DecisionQuestWares",
    "DeclareWarQuest",
    "DemolishBuildingsReaction",
    "DummyQuest",
    "EcoBalanceQuest",
    "EconomyHelperQuest",
    "EscortAirShipQuest",
    "EscortShipMultipleQuest",
    "EscortShipQuest",
    "EscortSubmarineMultipleQuest",
    "EscortSubmarineQuest",
    "ExplorerQuest",
    "FarmConnectionQuest",
    "FleetQuest",
    "FleetQuestAirship",
    "FleetQuestSubmarine",
    "FlotsamQuest",
    "FlotsamQuestUnderwater",
    "GetResidentLevelQuest",
    "GuidingEscortShipQuest",
    "GuidingEscortShipQuestScanner",
    "GuidingEscortSubmarineQuest",
    "GuidingEscortSubmarineQuestScanner",
    "HuntingAirship",
    "HuntingShip",
    "HuntingShipWithEscort",
    "HuntingSubmarine",
    "IngameReward",
    "IntroducedChapter",
    "InvisibleDeclareWarQuest",
    "InvisibleQuest",
    "InvisibleThirdpartyReaction",
    "IslandQuest",
    "IslandSelectObjectQuest",
    "LightTracking",
    "Mail",
    "MapQuest",
    "MapQuestUnderWater",
    "NeedWaresQuest",
    "OfferPeaceQuest",
    "ProtectionMoneyQuest",
    "ProtestQuest",
    "PuzzlePictureQuestUnderwater_Diver",
    "PuzzlePictureQuestUnderwater_Wale",
    "PuzzlePictureQuest_AntiDisaster",
    "PuzzlePictureQuest_Architect",
    "PuzzlePictureQuest_Bear",
    "PuzzlePictureQuest_Engineer",
    "PuzzlePictureQuest_Pilot",
    "PuzzlePictureQuest_Roudey",
    "PuzzlePictureQuest_Security",
    "PuzzlePictureQuest_Taxi",
    "QuestItem",
    "RelationQuest_Blockade",
    "RelationQuest_CatchShip",
    "RelationQuest_DestroyIsland",
    "RelationQuest_Friend",
    "RelationQuest_Rival",
    "RelicHunterQuest",
    "Reward",
    "RewardPool",
    "RobinsonCrusoeMapQuest",
    "ScenarioMission",
    "ShipAccidentQuest",
    "ShipBlockadeClientKontor",
    "ShipBlockadePlayerKontor",
    "ShipRewardQuest",
    "SmuggleQuest",
    "SmuggleQuestObject",
    "SmuggleQuestObjectUnderwater",
    "StatusQuestDelivery",
    "StoryQuest",
    "StreetConnectionQuest",
    "SubmarineAccidentQuest",
    "ThirdPartyEconomyReaction",
    "ThirdPartyReactionQuest",
    "ThirdpartyLoseCondition",
    "ThirdpartyReaction",
    "TradingRaceQuest",
    "TradingRaceQuestObject",
    "TradingRaceQuestOpponentObject",
    "TradingRaceQuestUnderWater",
    "TradingRaceQuestUnderWaterOpponent",
    "TreasureHuntQuest",
    "VehicleThief",
    "WareQuest",
    "WinConditionQuest",
    "WorldEventChapter",
    "WorldEventMission",
)
DATASETS = (
    "QuestType|QuestCondition|QuestCounter|QuestDifficulty|QuestEvent|QuestExecutionPlace|QuestFlag|QuestInfoText"
    "|QuestMission|QuestMultiplayerBehaviour|QuestProgress|QuestRewardPriority|QuestTooltip|RewardAmount|RewardCategory"
    "|RewardFlags|RewardText|RewardTextBonusContent|NativeRewardPool|NativeProductAmount|CG_QuestFrequency|HelperquestMail"
    "|HelperquestMailDescription|HelperquestTopic|HelperquestTopicImage|PuzzlePictureSpawnPosition|ShipBlockadeTarget"
)

SYSTEMS = (
    SSystem(
        "quests",
        "quests",
        "Quests: the quest frame and its twenty families, the characters' quest groups, the schedule and the rewards of the"
        " balancing, the reward assets and pools, the missions, the chapters and the mails",
        features=(
            *(SSelector(name) for name in TEMPLATES),
            SSelector(
                "DefaultValues",
                "^(questconfig:|ai:Quest/|game:(Mission|MissionBriefing|Mail|QuestItemScanner|Reward)/)",
            ),
            SSelector("DataSetItem", f"^({DATASETS})/"),
        ),
        tags=(
            "QuestType",
            "QuestInfoText",
            "QuestStoryText",
            "QuestFinishedMessage",
            "MultiplayerBehaviour",
            "InvitationNeeded",
            "FollowUpQuest",
            "SubQuests",
            "QuestToggle",
            "QuestMessages",
            "QuestStartTrigger",
            "QuestFailedTrigger",
            "Preconditions",
            "MinPlayerLevel",
            "PreconditionCheckDuration",
            "NeededObjects",
            "WinConditions",
            "ObjectsToWin",
            "PlayerCounterToWin",
            "SpecialWinconditions",
            "Execution",
            "ExecutionPlace",
            "RewardVariations",
            "RewardLink",
            "GetWares",
            "TradingRace",
            "CatchShip",
            "PuzzlePicture",
            "ThirdPartyQuest",
            "QuestGroups",
            "QuestNamePools",
            "MaxRunningQuests",
            "WelcomeQuest",
            "DefaultExecutionPlace",
            "MissionsRequired",
            "GameSettings",
            "QuestItem",
        ),
        kinds=(
            "quest-delivery",
            "quest-rescue",
            "quest-recovery",
            "quest-hunt",
            "quest-escort",
            "quest-race",
            "quest-mapping",
            "quest-puzzle",
            "quest-explorer",
            "quest-island",
            "quest-helper",
            "quest-decision",
            "quest-relation",
            "quest-reaction",
            "quest-item",
            "quest-scenario",
            "quest-reward",
            "quest-chapter",
            "quest-mission",
            "quest-mail",
            "item-quest",
            "ai-character",
        ),
        facts=(
            "2,203 assets of 90 templates carry a Quest block; they share one frame, filled in: QuestText 2,038 assets,"
            " Preconditions 1,947, Quest 1,942, Reward 1,777, Execution 1,008, QuestMessages 853, SelectObjectQuest 492, Time"
            " 465, WinConditions 353, FollowUpQuest 161, DecisionQuest 85, MinimapPing 50, QuestToggle 24 and SubQuests 22.",
            "A family adds one block of its own: GetWares 408 assets, TradingRace 293, CatchShip 292, MapQuest 145,"
            " PuzzlePicture 145, IslandQuest 124, EscortShip 124, Recover 81, GuidingEscort 52, NeededWares 44, ShipBlockade 32"
            " and GetResidentLevel 9; the relation quests add ThirdPartyQuest (172 assets) and 94 quests hold a QuestItem block.",
            "650 quests set a QuestType (DecisionQuest 168, FollowUpQuest 161, HelperQuest 123, RelationQuest 97, DummyQuest"
            " 40, StatusQuest 29, PeaceQuest 15, LoseQuest 8, WinQuest 4, ThirdPartyReaction 2, and one each of KillQuest,"
            " StoryQuest and MainQuest); the other 1,553 keep the property default SideQuest; the dataset has 19 types.",
            "Where a quest runs is Execution/ExecutionPlace: PlayerHarbour 385 assets, ClientArk 319, ClientShip 87,"
            " ClientWarehouse 68, None 29, PlayerArk 9, QuestObject 3, Default 2, SpawnedShip 1, PlayerKontor 1; the balancing"
            " names six places (ClientKontor, ClientShip, ClientArk, PlayerArk, SpawnedShip, PlayerResidentIslandHarbour).",
            "Preconditions/MinPlayerLevel (the progress level) is EndGame in 824 quests, LateGame in 388, MidGame in 251 and"
            " EarlyGame in 1; MultiplayerBehaviour is set to Local in 578 quests (the default is Default).",
            "39 of the 40 Reward assets list 1 to 5 RewardVariations (three in 17 of them) of products, pools or credits; 197"
            " RewardPool assets (the Standard block and one RewardPool block) hold ShipsPerLevel, Products, Items or"
            " RewardItems; the balancing grades them: RewardPercentages A to F (200, 150, 100, 50, 25, 5),"
            " RewardAmountModulator (six steps from VeryLess 10 to 30 percent up to Ultra 250 to 350) and"
            " RewardResourceAmount (Credits 1700, 1900, 4500, 5500 and Licences 60, 90, 110, 140 for the four levels).",
            "The schedule is in the balancing: StandardQuests start after 2400000 to 3600000 ms, repeat every 2100000 to"
            " 3600000 ms and allow 2, 2, 3 and 4 running quests by level; SpecialQuests start after 3300000 to 5400000 ms and"
            " repeat every 3600000 to 6900000 ms; HelperQuestCooldown is 8000 and MaxPlayingTime Short, Medium, Long and"
            " VeryLong 3600000, 7200000, 18000000 and 36000000 ms.",
            "34 character assets (Faction 6, FactionGuru 3, three each of the Pirate, Raider and five rival types, and EVE,"
            " the resident profile, the black market trader and the Aquanauts) list their QuestGroups; only 7 of them (four"
            " Faction and the three FactionGuru) also list QuestNamePools; the defaults are MaxRunningQuests 1,"
            " CheckMaxRunningPools 1, WelcomeQuest 0 and DefaultExecutionPlace ClientKontor.",
            "62 missions of five templates (ScenarioMission 26, WorldEventMission 16, CampaignMission 12, ChallengeMission 5,"
            " ContinuousMission 3) hold GameSettings; 50 chapters of five templates (ConquestChapter 31, Chapter 10,"
            " WorldEventChapter 5, IntroducedChapter 3, ChapterContainer 1) list missions or chapters; the ContinuousMissions"
            " of the balancing are the three missions of the chapter Continuous.",
            "66 Mail assets hold Content (a text), Sender (a character profile) and an AudioList; no asset holds the draw of"
            " the next quest, the start check or the invitation: the data has the frame, the tables and the numbers.",
        ),
    ),
)
