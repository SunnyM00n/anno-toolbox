"""The diplomacy system of 2070's reference sheet: the treaties, the paid actions, the points and the rivals' wars.

A character (``Pirate``, ``Rival``, ``Faction``, ``PlayerProfile`` ...) holds a ``Diplomacy`` block (treaty, friends,
rivals, wars) and a ``DiplomacyActions`` block (its action list and the diplomacy points); the actions themselves are assets
of 19 templates in ``features/diplomacyactions.xml`` and their choices 6 more. The base game's balancing adds the defaults and the
take-over of towns. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

ACTION_TEMPLATES = (
    "DiplomacyAction",
    "DiplomacyActionPlayerFlag",
    "DiplomacyActionBlockTrade",
    "PriceDumpingAction",
    "InvestmentAction",
    "MoneyLenderAction",
    "OfferCreditsAction",
    "DemandCreditsAction",
    "EmploymentContractAction",
    "CityProtectionLawAction",
    "StopExpansionAction",
    "TradingRouteAgreementAction",
    "SpecialSupplyAction",
    "DemandQuestAction",
    "DurationOfStayAction",
    "JobAction",
    "RelicHunterAction",
    "RepairServiceAction",
    "TakeOverAction",
)
CHOICE_TEMPLATES = (
    "InvestmentChoice",
    "MoneyLenderChoice",
    "EmploymentContractChoice",
    "SupportFleetChoice",
    "SpecialSupplyChoice",
    "RelicHunterChoice",
)
QUEST_TEMPLATES = (
    "DeclareWarQuest",
    "OfferPeaceQuest",
    "InvisibleDeclareWarQuest",
    "ProtectionMoneyQuest",
    "ThirdpartyReaction",
    "InvisibleThirdpartyReaction",
    "ThirdPartyEconomyReaction",
)
DATASETS = (
    "Treaty|PlayerFlag|PlayerFunction|DiplomacyActionDisabledReason|DiplomacyActionIntensity|DiplomacyCounter|DiplomacyLevel"
    "|DiplomacyPointRate|DiplomacyTargetPlayer|DiplomacyText|ThirdPartyReaction|ThirdpartyFunction|ThirdPartyExecutor"
    "|ReputationLevel|CG_InitialTreaty|CG_InitialPeaceTreaty|CG_InitialPeaceDuration"
)

SYSTEMS = (
    SSystem(
        "diplomacy",
        "diplomacy",
        "Diplomacy: the treaty of war and peace, the characters' action lists and diplomacy points, the 46 paid actions and"
        " their choices, the rivals' wars, the take-over of towns, the quests that declare war or offer peace and the"
        " reactions of the third parties",
        features=(
            *(SSelector(name) for name in (*ACTION_TEMPLATES, *CHOICE_TEMPLATES, *QUEST_TEMPLATES)),
            SSelector("WorldPatronDiplomacyPreconditions"),
            SSelector("WorldPatronMarketPower"),
            SSelector(
                "DefaultValues",
                "^(ai:(Diplomacy|DiplomacyActions|TownAcquisition)/|game:Balancing/(Diplomacy|TownAcquisition)$"
                "|features:(DiplomacyAction|DiplomacyUpgrade|TributeUpgrade|ForceTreatyBalancing|PlayerFlagAction"
                "|BlockPlayerFunctionAction|EmploymentContractAction|InvestmentAction|SupportFleetAction)/"
                "|questconfig:(DiplomacyReward|ThirdPartyReaction)/)",
            ),
            SSelector("DataSetItem", f"^({DATASETS})/"),
        ),
        tags=(
            "Diplomacy",
            "DiplomacyActions",
            "Friends",
            "Rivals",
            "StartTreaty",
            "WarWithRivals",
            "StartDiplomacyPoints",
            "DiplomacyPointGenerationLevels",
            "Treaties",
            "NeededLevel",
            "SlotPosition",
            "ActionVariations",
            "ActionChoices",
            "ActionCooldown",
            "ResourceCostPercentage",
            "ForceCost",
            "CanBeForced",
            "HasInvitation",
            "ActivationCount",
            "RewardDiplomacyPoints",
            "DiplomacyPointAmount",
            "TownAcquisition",
            "ShareRebuyFactor",
            "TreatyState",
            "NeededPlayerFlags",
            "ThirdPartyReaction",
            "DiplomacyReward",
            "DiplomacyUpgrade",
            "TributeUpgrade",
        ),
        kinds=(
            "diplomacy-action",
            "diplomacy-offer",
            "diplomacy-choice",
            "diplomacy-world-patron",
            "quest-relation",
            "quest-reaction",
            "ai-character",
            "ai-faction",
            "ai-player-profile",
        ),
        facts=(
            "46 action assets of 19 templates: 17 generic ones (9 DiplomacyAction, 7 DiplomacyActionPlayerFlag, 1"
            " DiplomacyActionBlockTrade) and 29 offers of 16 templates (price dumping 3, investment 4, money lender 2,"
            " offer and demand credits 2 each, license trade 2, city protection 2, stop expansion 2, trading route"
            " agreement 2, large stock 2, and one each of demand quest, duration of stay, job, relic hunter, repair"
            " service and take-over); 45 choice assets of 6 templates are their options.",
            "An action holds ActionVariations (three per asset in 41 of them, one in a campaign test asset, none in"
            " DeclareWar, DemandQuest and Job; the take-over has no DiplomacyAction block) with Text, Tooltip,"
            " ResourceCost, Duration, ForceCost, ActivationCount, SuccessPercentage (4 variations) and"
            " RewardDiplomacyPoints (3 variations); the ActionCooldown is in ms (Ceasefire 4500000, Request Peace 300000).",
            "ResourceCostPercentage scales the cost by progress level (EarlyGame, MidGame, LateGame, EndGame): mostly 100,"
            " 200, 300, 400; the four support fleets 100, 100, 200, 300; the money lenders end at 500, DemandCredits at 700"
            " and the price dumping actions at 900.",
            "Only the four InvestmentAction assets name ActionChoices; an investment choice holds a MinUpdatePercentage,"
            " a MaxUpdatePercentage and a PayBackPercentage, a money lender choice a PayBackPercentage (110 in the first), a"
            " support fleet choice the fleet per progress level.",
            "A character lists its actions in DiplomacyActions/Actions (action, Treaties flags, NeededLevel, SlotPosition):"
            " the Pirates and the five rivals 9, the Raiders 4, the six Faction assets 5 each (leaders), the black market"
            " trader and the Aquanauts 5, each of the 29 player profiles 8 (the multiplayer set); the three FactionGuru"
            " assets list no action, only DiplomacyPointGenerationLevels.",
            "StartDiplomacyPoints defaults to 50; it is 30 on the six Faction assets and the Supporters and 0 on all other"
            " characters. DiplomacyPointGenerationLevels lists limits per level (the default 25, 60 and 80, a rival 30, 60,"
            " 100, 100) and points per minute for war (the file stores 4096 times the value: a Rival's 2048 is 0.5, an"
            " Oil Baron's 8192 is 2).",
            "The default StartTreaty is Peace; only the Pirates and the Raiders (3 assets each, one per difficulty) start"
            " at War. IceAgeDuration is 1800000 ms. ForceTreatyBalancing (NewTreaty War), DiplomacyUpgrade (seven fields:"
            " Ingratiate, Intimidate, CorsairTradeDuration) and TributeUpgrade are sections of the defaults that no asset"
            " sets.",
            "WarWithRivals sits in 18 assets (the Pirates and the five rivals, three each): MaxEnemies, CheckInterval,"
            " Duration (ms), Preconditions and AbortConditions on ColonizedIslands, MinStrengthPercentage 150 and the"
            " Enemies list; the default CheckInterval holds Min 7200000 above Max 3600000.",
            "The take-over of towns: the five rivals (15 assets) hold a TownAcquisition block (AcquisitionRetryTime,"
            " AcquisitionValue, Aggressive, ShareRebuyFactor ...); the Balancing asset holds SharesPerIsland 5,"
            " StartIslandShares 3, SharesNeededForTakeover 3 and a TownAcquisitionCooldown of 600000 ms, and TakeOverAction"
            " (2600090) is the action asset.",
            "The world patrons' diplomacy: EcoPatronAction04 (WorldPatronDiplomacyPreconditions, DiplomacyPointAmount"
            " -30) and TycoonPatronAction01 (WorldPatronMarketPower) are two of the council's twelve patron actions.",
            "Quests turn the treaty: 17 DeclareWarQuest, 8 OfferPeaceQuest, 1 InvisibleDeclareWarQuest and 1"
            " ProtectionMoneyQuest assets; 56 ThirdpartyReaction, 3 InvisibleThirdpartyReaction and 2"
            " ThirdPartyEconomyReaction assets react to what the player did; the ThirdPartyReaction dataset names 21"
            " reactions (IncreaseReputation, DecreaseReputation, DeclareWar, SetPeace, StartIceAge, StartProtest ...), and"
            " TreatyState is a precondition in 145 assets of 13 templates (Peace 134 times, War 11).",
            "RewardDiplomacyPoints sits in 1,032 assets of 55 templates (1,007 quests, 24 Reward assets and the"
            " OfferCreditsAction 2114, in three variations): 986 values of 10, 44 of 20 and one each of 1, 5, 30 and 40.",
            "The treaty is the dataset Treaty (War, Peace) and the diplomacy level the dataset DiplomacyLevel; no asset"
            " holds how points grow, fall or reset when the treaty changes: the data has the lists, limits and numbers, and a"
            " ThirdpartyReaction names its effect in Reactions (the first two raise the reputation by ReactionValue 10"
            " and 15).",
        ),
    ),
)
