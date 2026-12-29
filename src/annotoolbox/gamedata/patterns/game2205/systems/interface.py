"""The interface-feedback systems of 2205's reference sheet: notifications, the traffic feedback, tips and the info layer,
and the achievements and the store.

2205 says what happened to the player in four ways: a notification (side, main, character or voice), a 3D icon over an
object (the info layer), a tip on hover (a tree of rows with conditions) and an achievement or a store reward
(docs/reference/asset-patterns.md, "Anno 2205").
Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "notifications-feedback-tips",
        "interface",
        "Notifications, the traffic feedback of a city, info tips and the icons of the info layer",
        features=(
            SSelector("NotificationConfiguration"),
            SSelector("InfoLayerIcon"),
            SSelector("InfoTip"),
            SSelector("InteractionFeedback"),
            SSelector("FeedbackDescription"),
            SSelector("FeedbackParametersGlobal"),
            SSelector("FeedbackPerson"),
            SSelector("FeedbackVehicle"),
            SSelector("FeedbackObject"),
            SSelector("FeedbackController"),
            SSelector("TradeFeedbackVehicle"),
            SSelector("TutorialQuest"),
        ),
        ui_features=(
            SSelector("InfoBarFrame"),
            SSelector("StrategicViewFrame"),
        ),
        tags=(
            "NotificationType",
            "NotificationBlockingTime",
            "NotificationAudioAsset",
            "NotificationSideLayout",
            "NotificationSideSubtitle",
            "NotificationMainCallbackType",
            "RequiresPreviousBigFiveContact",
            "InfoLayerIcon",
            "PopupDelay",
            "TooltipContent",
            "InfoTipContent",
            "InfoTipRows",
            "InfoTipTypeCondition",
            "InfoTipTypeIterator",
            "VisibilityCondition",
            "FeedbackDescription",
            "TierPersons",
            "TierVehicles",
            "SpecialLayers",
            "LogisticVehicles",
            "NightPopulationFactorVehicles",
            "PersonCfgPath",
            "VehicleCfgPath",
            "TrafficSound",
            "=ActionTriggerSideFeedbackNotification",
            "=ActionTriggerMainFeedbackNotification",
            "=ActionTriggerThirdpartyNotification",
            "=ActionTriggerVoicePlayback",
            "=ActionTriggerOnscreenText",
            "=ITT_SubCondition",
            "=ITT_DynamicIterator",
        ),
        movies=(
            r"NotificationMain|NotificationSide|NotificationCharacter|ThirdPartyVideo|OnScreenText|InfoTip|NewsPopup|NonModalConfirmationPopup|Popup",
        ),
        kinds=("ui-notification", "ui-info-tip", "ui-infolayer-icon", "ui-feedback", "ui-interaction-feedback"),
        facts=(
            "A notification is an asset (NotificationConfiguration, 163) whose NotificationType is a nested template, one"
            " of five: a third-party notification (a character speaks: a profile and a subtitle, 112), a side feedback"
            " notification (a layout, an icon and subtitles, 33), a voice playback with a subtitle (13), a main feedback"
            " notification (a title, a description, an icon and a callback type such as Achievement, 4) and an on-screen"
            " text (1). The common fields are the text, an audio asset (two sounds) and a blocking time that keeps the same"
            " notification from repeating (1 to 15 seconds).",
            "Quests fire the same actions without an asset of their own: the third-party notification is named in 225"
            " places (the asset 112, triggers 43, main quests 41, session story quests 16), the main feedback notification"
            " in 46 (40 of them session story quests) and the voice playback in 39 (26 in event sessions).",
            "Ten notifications wait for the first contact with a rival corporation (RequiresPreviousBigFiveContact); the"
            " auctions have one per corporation and result, and the orbit names ten of its own"
            " (OrbitNotificationConfiguration).",
            "The info layer is a set of icons over an object (InfoLayerIcon, 63): a 3D config file, a pop-up delay (none,"
            " 2 or 3 seconds) and a tooltip tree. They carry the problems a building shows (missing goods, no traffic"
            " connection, no shield, energy and workforce missing) and the events of a session (an auction planned or"
            " running).",
            "A tip is a tree of rows (InfoTip, 518: TooltipContent/InfoTipContent). The rows are ITT_ templates: header,"
            " subheader, description, spacer, a double header, a short icon text, an icon with a text and a value (from a"
            " file or from an asset), an iterator over a resource (a list of costs, products, the next level's rewards) and a"
            " sub condition that shows a row list only while a named visibility condition holds (VisibilityCondition: the"
            " engine's list of conditions, such as IsEnergyBuilding, FactoryHasProblems, IsWorldMarketLocked); a row can sit"
            " in a ConditionNotMet branch that shows when the condition fails. Rows nest to four levels, more through the"
            " branches.",
            "The traffic of a city is its feedback: a FeedbackDescription per region (4) lists persons and vehicles by"
            " building tier (TIER_1 to TIER_4: speed, units and paths per building, the assets to select from with a relative"
            " probability), logistic vehicles per product, special layers (police, train, stadium zeppelin and more, with"
            " spawn times) and a factor that thins the traffic at night; the persons (FeedbackPerson, 20) and vehicles"
            " (FeedbackVehicle, 44) are the assets it picks, each with a model file and for vehicles a traffic sound.",
            "Interaction feedback (InteractionFeedback, 10: default, pickup, deliver, attached deliver, event deliver, drag)"
            " is what a ship shows while it works on an object: a cursor, an effect, a time (3 seconds), an info layer icon"
            " and the texts for the way there and the wait for the menu.",
            "The tutorial quests (TutorialQuest, 55) are tips by situation, named for the case and the player's"
            " progress ('Bankrupt Easy 1-4', 'Bankrupt Normal 5-9'): they are quests, with preconditions and a reward.",
            "The data holds the texts, the lists and the conditions; when a notification fires, and which of a tier's"
            " persons walks, is the engine's.",
        ),
    ),
    SSystem(
        "achievements-store",
        "interface",
        "Achievements and the store: the achievements with their points and triggers, the reward tiers, the Ubisoft"
        " account's actions, products and rewards",
        features=(
            SSelector("Achievement"),
            SSelector("AchievementReward"),
            SSelector("UplayAction"),
            SSelector("UplayProduct"),
            SSelector("UplayReward"),
            SSelector("CorporationAchievements"),
        ),
        ui_features=(
            SSelector("InfoTip", "(?i)achievement|uplay"),
            SSelector("NotificationConfiguration", "(?i)achievement|uplay"),
        ),
        tags=(
            "AchievementUPlayID",
            "AchievementPoints",
            "AchievementCategory",
            "AchievementUPlayIcon",
            "AchievementTitle",
            "AchievementSubtitleOverride",
            "UplayActionID",
            "UplayActionPoints",
            "UplayProductID",
            "UplayProductUnlocks",
            "LocksToCorporation",
            "UplayRewardID",
            "UplayRewardPoints",
            "UplayRewardUnlocks",
            "DLCDependency",
            "NumberOfAchievementsText",
            "=AchievementPoints",
            "=Account",
        ),
        movies=(r"Achievements|UplayAction",),
        kinds=("meta-achievement", "meta-store", "meta-progress", "meta-trigger"),
        facts=(
            "An achievement is a trigger with a title (Achievement, 191): an id for the account service"
            " (AchievementUPlayID, unique), a category (Quests, Construction, Trade, one per content pack and more), an"
            " icon, a description and, for 57 of them, points (20, 30 or 40). Its Trigger/TriggerCondition is the same"
            " condition tree the quests use: 109 are a player counter, 35 are always true, 19 an event, 10 a research.",
            "The conditions are named by a template and a counter or event: the counters are the player counters of the"
            " quests (QuestsSolvedPlayerOptional, QuestsSolvedByGUID, PopulationByLevel, GoodsSupply and more), the events"
            " QuestStarted and QuestSuccessfullyResolved (a quest as the context asset), trade routes between two sectors"
            " (ConditionTradeRoute, 85 sub conditions), upgraded monuments and unlocks; a few ask for the difficulty or a"
            " happy event (AnnoDay).",
            "A content pack's achievements are locked by DLCDependency until the pack is owned (54 of 191); the same field"
            " locks buildings, modules and bridges (187 places in all).",
            "Seven achievements are UplayAction assets (UplayActionID, points): the account service's own actions, each with"
            " a trigger of the same kind (a quest resolved, an event session won).",
            "Twelve reward tiers (AchievementReward) unlock by the points a player has gathered over all games"
            " (PlayerCounter AchievementPoints in the Account scope, 225 to 2,700 in steps of 225); the rewards are the"
            " corporation logos the player may select.",
            "The store side is two lists of 12: UplayProduct (a product id, texts, the assets it unlocks, and for three of"
            " them a lock to the corporation) and UplayReward (a reward id such as ANNO6REWARD01, a point price on one, and"
            " the assets it unlocks); both are Locked assets, unlocked by owning the product or spending the points.",
            "The interface counts them (CorporationAchievements: the text of the achievements count) and shows a main"
            " feedback notification with the callback type Achievement when one is reached.",
            "Whether the account service accepts anything beyond what the files name (ids, points) is outside the files;"
            " nothing here was run against it.",
        ),
    ),
)
