"""The corporate war systems of 2205's reference sheet: dominance, economic warfare and espionage.

The endgame of 2205 is a contest of the player's corporation with the five AI corporations over the shares of the
industries and the world market (docs/reference/asset-patterns.md, "Anno 2205"). Nothing
here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "dominance",
        "dominance",
        "Dominance: the industry a corporation holds, the effects that dominance gives, the difficulty switches and the"
        " quests that win or lose it",
        features=(
            SSelector("DominanceEffect"),
            SSelector("DominanceDifficulty"),
            SSelector("DominanceQuestCompetitor"),
            SSelector("DominanceQuestPlayer"),
            SSelector("IndustryTypeList"),
            SSelector("IndustryTypeProductList"),
        ),
        ui_features=(SSelector("PopupSharesResultFrame"), SSelector("InfoTip", "(?i)dominance")),
        tags=(
            "CorporationEffect",
            "DominanceThreshold",
            "PlayerDominanceMultiplier",
            "IndustryTypeArray",
            "OwnSharesEffects",
            "EffectByShareNumber",
            "IndustryMode",
            "BrandedModuleIgnorePermission",
            "AffectedIndustry",
            "DifficultyDominanceAgriculture",
            "DifficultyDominanceBiotech",
            "DifficultyDominanceEnergy",
            "DifficultyDominanceHeavy",
            "DifficultyDominanceHiTech",
            "IndustryDominanceIndustryType",
            "IndustryDominanceParticipantID",
            "IndustryDominanceOperator",
            "DominancePopupMode",
            "DominancePopupIndustryType",
            "DominancePopupBig5Corporation",
            "WinDominanceIndustry",
            "WinDominanceWinner",
            "=ConditionIndustryDominance",
            "=ActionWinDominance",
            "=ActionTriggerDominancePopup",
            "=ConditionCorporationDifficulty",
        ),
        movies=(
            r"EconomicWarfare|EconomicDominance|EconomicShares|EconomicEspionage|PopupSharesResult|EndgameActivation",
        ),
        kinds=("science-dominance-effect", "meta-dominance", "quest-dominance"),
        facts=(
            "Five industries (Agriculture, Biotech, Energy, Heavy, HiTech) are the dominance fields; IndustryTypeList is the"
            " one asset that lists, per industry, its buildings (AssetList), its difficulty text, the unlock that lets the"
            " player build branded modules without items and the effects of owning shares by the number of shares, once"
            " for each of three levels (Easy, Medium, Hard).",
            "DominanceEffect (150, named 'Agriculture Industry Effect 1 Share Easy' and so on) is an effect asset of the"
            " corporation: it carries the CorporationEffect and BuildingEffect blocks that the research effects (71) and"
            " research building effects (28) carry, with the three upgrade blocks (FactoryUpgrade, ModuleLimitUpgrade,"
            " PopulationUpgrade) and an affected industry; the share lists of the IndustryTypeList point at these assets.",
            "A DominanceDifficulty (5, one per industry, named '<industry> Industry Difficulty Setting') has no block of"
            " its own in the data. The switches are fields of the condition ConditionCorporationDifficulty"
            " (DifficultyDominanceAgriculture, Biotech, Energy, Heavy, HiTech: On or Off), which the quests ask: the"
            " corporation's difficulty decides which industries can be dominated.",
            "The contest is run by quests: DominanceQuestCompetitor (25: one per AI corporation and industry) and"
            " DominanceQuestPlayer (5: the player) win when ConditionIndustryDominance holds (an operator, which is always"
            " LessThan, an industry and a participant), end in ActionWinDominance and show a result pop-up"
            " (ActionTriggerDominancePopup, with a mode: CompanyIndustryDominance 25, PlayerIndustryDominance 5; the"
            " pop-up frame also has company bankrupt and player owns company).",
            "The threshold that starts the dominance quest is the world market domination value the player must pass"
            " (EconomicWarfareFeature/DominanceThreshold, 0 to 1, the schema's words); PlayerDominanceMultiplier holds one"
            " multiplier per industry.",
        ),
    ),
    SSystem(
        "economic-warfare",
        "dominance",
        "Economic warfare: the share market, the corporation's levels, the influence it earns and the scaling of the AI"
        " corporations",
        features=(
            SSelector("EconomicWarfareFeature"),
            SSelector("ShareMarket"),
            SSelector("PlayerCorporation"),
            SSelector("NpcEconomyScaling"),
            SSelector("CorporationProfile"),
        ),
        ui_features=(SSelector("CorporationDifficultySelectionFrame"), SSelector("InfoTip", "(?i)share|influence")),
        tags=(
            "EconomicWarfareFeature",
            "ShareMarket",
            "ShareValue",
            "FreeShareValue",
            "EnemyShareValue",
            "FirstShareValueBonus",
            "StartShareModifier",
            "ShareOwnedModifier",
            "StartBalanceModifier",
            "BalanceRankModifier",
            "InfluenceConversion",
            "InfluenceMultiplier",
            "InfluenceActivationGeneration",
            "XpRequirementFactor",
            "XpRequirementTimeOffset",
            "LowerLevelRange",
            "UpperLevelRange",
            "AIAuctionTickRoot",
            "AIStrategyTickRoot",
            "BiddingRaises",
            "AuctionLengthShare",
            "AuctionLengthFacility",
            "NumberOfShares",
            "PreOwnedShares",
            "PercentOfCorporation",
            "StartInfluence",
            "InfluencePerLevel",
            "InfluenceRankModifier",
            "TradeRouteAdminCostsScaling",
            "WorldMarketRouteLimitScaling",
            "BalanceStates",
            "IndustryBalanceScalings",
            "EconomyStepDuration",
            "CorporationScalingValue",
            "NpcCorporation",
            "NpcLevelUpRules",
            "NpcTraits",
            "NpcStartLevel",
            "NpcOvertookNotification",
            "NpcOvertakenNotification",
            "=ActionBankrupt",
            "=ConditionCorporationName",
        ),
        movies=(
            r"EconomicWarfare|EconomicDominance|EconomicShares|EconomicEspionage|PopupSharesResult|EndgameActivation",
        ),
        kinds=("meta-profile", "economy-balancing"),
        facts=(
            "EconomicWarfareFeature (1) is the balancing asset of the endgame: the base value of a share by the"
            " corporation's level (ShareValue), the fractions for a free, an enemy-owned and a self-owned share, the"
            " modifiers by rank and by shares owned, the influence a credit value is worth (InfluenceConversion, a table"
            " of 25), the experience a level needs, the level range an AI corporation is set to when the endgame starts,"
            " and the ticks of the AI's auctions and strategy.",
            "ShareMarket (1) is the auction of shares and facilities: ten shares (seven pre-owned), the"
            " lengths of an auction, the bidding raises by the current bid and what the AI's hacker costs in influence.",
            "PlayerCorporation (1) sets the player's influence (the start value, the gain per level, a rank modifier) and"
            " scales the trade route admin costs and the world market route limit (CorporationScalingValue);"
            " NpcEconomyScaling (1) moves the AI corporations' balance in steps by five business states and five"
            " industries.",
            "Influence is the currency of the espionage actions (each has InfluenceCosts); the schema calls the start value"
            " the influence per hour the player gains on level 1, and a credit value converts to influence through the"
            " table of the feature.",
            "A CorporationProfile (7) is an AI corporation: the five of the Big Five (named in quests as BigFiveCorporation1"
            " to 5 and ParticipantBigFive1 to 5) and two more (Eden Laboratories and A.D.A.M.). It has a name, a logo, a"
            " portrait and a color, and the NpcCorporation block: its industry, its start level, rules for gaining levels,"
            " a start value per trait (agriculture, biotech, electronics, energy and others) and the two notifications for"
            " overtaking and being overtaken.",
        ),
    ),
    SSystem(
        "espionage",
        "dominance",
        "Espionage: the agents, the security levels of a corporation and the five actions the player can run against it",
        features=(
            SSelector("EspionageFeature"),
            SSelector("BadRating"),
            SSelector("Cyberattack"),
            SSelector("Innovation"),
            SSelector("Insider"),
            SSelector("ProductRecall"),
        ),
        ui_features=(SSelector("InfoTip", "(?i)espionage|agent|security"),),
        tags=(
            "EspionageFeature",
            "EspionageAction",
            "EspionageID",
            "BaseSuccessChance",
            "InfluenceCosts",
            "InfluenceCostsIncrease",
            "NeedsAgentForExecution",
            "RaisesSecurityLevel",
            "IsAlwaysSuccessful",
            "AgentsOnStart",
            "MaxAgents",
            "SuccessChanceByAgent",
            "BaseSecurityConsumption",
            "SecurityConsumptionDecrease",
            "SecurityGainOnFailure",
            "SecurityGainOnSuccess",
            "SecurityLevelStates",
            "SecurityMaxState",
            "SecurityMinState",
            "SecurityStartLevel",
            "ChanceDecrease",
            "LosingDuration",
            "BoomingDuration",
            "PercentageStolen",
            "CreditsReduction",
            "InfluenceReduction",
            "AIHackerInfluenceCost",
            "AIHackerMoneyPercentage",
            "=ConditionEspionageAction",
            "=ConditionEspionageAuctionAction",
        ),
        movies=(
            r"EconomicWarfare|EconomicDominance|EconomicShares|EconomicEspionage|PopupSharesResult|EndgameActivation",
        ),
        kinds=("economy-espionage",),
        facts=(
            "EspionageFeature (1) holds the rules shared by every action: the agents (the number at the start, the most"
            " the player can set in another corporation, the success chance each adds), the security a corporation loses"
            " per minute with no agent and what each agent takes off that, the security points an action gains on success"
            " and on failure by corporation, and the three security states (Aware, Alert, CodeRed) with the level each"
            " starts at and a ChanceDecrease each.",
            "An action is an asset of its own template with an EspionageAction block (an id, the influence it costs, a base"
            " success chance, whether it needs an agent and whether it raises the security level) and a block of its own:"
            " BadRating (the duration a corporation is rated down), Cyberattack (the share of money stolen), Innovation"
            " (the duration of a boom), ProductRecall (a cut of credits and of influence) and Insider (always successful;"
            " InfluenceCostsIncrease raises its cost).",
            "A corporation has a lowest and a highest security state the actions may move it to (SecurityMinState,"
            " SecurityMaxState by corporation), so the five corporations differ in how well they are guarded.",
            "A quest or a trigger can ask for an action (ConditionEspionageAction) and for one in the share auction"
            " (ConditionEspionageAuctionAction).",
        ),
    ),
)
