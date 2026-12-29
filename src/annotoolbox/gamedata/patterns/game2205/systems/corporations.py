"""The corporation systems of 2205's reference sheet: the other corporations and their decisions, and the difficulty.

The other corporations (the Big Five and two more) are profiles with a level curve plus a decision tree that picks their
auctions and attacks; the difficulty is one asset of levels per setting and presets that select a level each
(docs/reference/asset-patterns.md, "Anno 2205"). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "other-corporations",
        "corporations",
        "The other corporations: the profiles and their levels, the share market, the bidding factors and the decision"
        " tables that choose an auction or an attack",
        features=(
            SSelector("CorporationProfile"),
            SSelector("AIProfile"),
            SSelector("AIBidding"),
            SSelector("DecisionNode"),
            SSelector("WeightedDecision"),
            SSelector("ShareMarket"),
            SSelector("VotingOption", "Big Five"),
        ),
        ui_features=(
            SSelector("NotificationConfiguration", "(?i)^(auction|sharemarket|npc)"),
            SSelector("InfoLayerIcon", "Auction"),
            SSelector("InfoTip", "(?i)shares?frame|auction"),
            SSelector("PopupSharesResultFrame"),
        ),
        tags=(
            "CorporationProfile",
            "NpcCorporation",
            "NpcLevelUpRules",
            "NpcStartLevel",
            "NpcTraits",
            "NpcOvertakenNotification",
            "NpcOvertookNotification",
            "ProfileColor",
            "AIProfiles",
            "AIBidding",
            "TypeFactor",
            "SpecialRoleFactor",
            "CorporationRankFactor",
            "IndustryDominationFactor",
            "AuctionBlockTime",
            "DecisionList",
            "LeadToDecider",
            "ExecuteAction",
            "SetAttackType",
            "SetAttackedIndustry",
            "SetAttackedParticipant",
            "=DecisionAbsoluteCheck",
            "=DecisionRatioCheck",
            "=ShareCount",
            "=CreditValue",
            "=InfluenceValue",
            "=TimeValue",
            "=SharesOwned",
        ),
        movies=(r"ProfileSelection|Corporation|CorporationCreationFrame",),
        kinds=("meta-profile", "meta-decision", "meta-vote", "meta-dominance"),
        facts=(
            "A rival corporation is a CorporationProfile (7: the Big Five in the base game and one more each from"
            " 'dlc01' and 'dlc02') with a name, a logo, a portrait, a color and an industry, and an NpcCorporation block that"
            " gives it a start level (NpcStartLevel) and a start value per industry trait (NpcTraits: agriculture,"
            " biotech, electronics, energy; a range per trait). It rises by NpcLevelUpRules (a compare value and how"
            " many levels a pass gives, 3 rules each for the five), and two notifications name the moment it overtakes the"
            " player or is overtaken (NpcOvertookNotification, NpcOvertakenNotification).",
            "The same five also stand as voting options (VotingOption 'Big Five'); the third-party advisors (Profile, 32)"
            " are not corporations.",
            "The AI profile asset is an empty shell (AIProfile 'DefaultAI', a single AIProfiles block with no field): the"
            " behavior is in the bidding asset and the decision tables.",
            "Bidding (AIBidding, 1): a factor per auction type (ShareAuction, FacilityAuction), per rank of the corporation"
            " (6) and per industry domination (5), a factor for an underrated price, seven role factors"
            " (currentOwner, auctionStarter, wantMyShareBack, IAmLosing, ItsAStrat, HavingMajority, NearingSet), a"
            " random range, the time an auction is blocked, a transaction tax and an influence cost for each of the three"
            " influence actions (Block, Underrate, Tax).",
            "Decisions are two linked asset types, all of them in the free content pack 'fcp02b' (the base game has the"
            " bidding asset and the share market, and no table). A DecisionNode (13) lists WeightedDecision assets (42 entries); a"
            " WeightedDecision (45) holds checks (Decisions: 27 entries, each a DecisionRatioCheck 16 or"
            " DecisionAbsoluteCheck 11 over a value type: CreditValue 14, ShareCount 7, InfluenceValue 3, TimeValue 3, in"
            " the context Self or the running auction, with a weight) and either leads to a further node"
            " (LeadToDecider, 17) or executes an action (ExecuteAction, 22: StartBiggestShareAuction 7,"
            " StartBiggestFacilityAuction 6, FollowShareStrategy 3, DoSmallBid 2, DoBigBid, SellWorstShare, HackerSuccess,"
            " HackerFail).",
            "An attack is set by variables of the decision: who attacks (always Self), who is attacked (the Player 9, or"
            " one of the five by name), which industry (Agriculture, HiTech, Biotech, Energy) and the attack type (always"
            " FacilityAuction). The strategy's root node asks first whether the corporation still owns a share.",
            "The interface names the corporations by notifications for each (won or lost an auction against the player,"
            " by corporation, plus the share market's started and won) and by info tips for the share frame.",
            "The weights and the choice among equal ones are the engine's; the data holds the tables, not the draw.",
        ),
    ),
    SSystem(
        "difficulty",
        "corporations",
        "Difficulty: the settings with a level each, the presets that pick the levels, the points a level costs and the"
        " permission to raise a setting during a game",
        features=(
            SSelector("DifficultyBalancing"),
            SSelector("DifficultyUpgradePermission"),
            SSelector("DominanceDifficulty"),
            SSelector("MilitaryDifficulty"),
            SSelector("SessionEventDifficluty"),
        ),
        ui_features=(
            SSelector("CorporationDifficultySelectionFrame"),
            SSelector("InfoTip", "(?i)difficult"),
            SSelector("NotificationConfiguration", "(?i)difficult"),
        ),
        tags=(
            "DifficultySettings",
            "Presets",
            "PointsNeeded",
            "UpgradableSettings",
            "SettingCategory",
            "DifficultyUpgradeText",
            "DisabledQuestPools",
            "IncreasingDistributionCenterCosts",
            "RareMaterialTypeInRegion",
            "BailoutLiquidationPercent",
            "RefundPercent",
            "ConsumptionFactor",
            "TaxBonusPercent",
            "StartProductsPercent",
            "RefillRatePercent",
            "MaxOfferPricePercent",
            "TaxReductionFactor",
            "NpcLevelSpeed",
            "ValidForDifficultyDCOutput",
            "ValidForDifficultyWorkforce",
            "=ConditionCorporationDifficulty",
        ),
        movies=(r"DifficultyUpgrade|CorporationDifficultySelection",),
        kinds=("economy-balancing", "military-difficulty", "meta-dominance", "event-session"),
        facts=(
            "One asset holds the whole difficulty (DifficultyBalancing 'DifficultySettings'): 24 settings with a"
            " description text, each a list of named levels with the values the engine reads (and the military sector"
            " effects and a dominance switch per industry beside them). The settings are: loss condition, revenue, start credits,"
            " construction cost refund, distribution center output, optional quest frequency, rewards and timeout,"
            " pickup quests, military progress, invasions, enemy strength and sector effects, relocation of buildings,"
            " trader refill rate and prices, destructible ships, inactive costs, permanent and temporary sector effects,"
            " the rivals' level speed, workforce, consumption, taxes from satisfaction and the dominance share bonus.",
            "A level is a name (a text), the points it costs (Points) and its value fields: a percentage or factor"
            " (RefundPercent, ConsumptionFactor, TaxBonusPercent, StartProductsPercent, RefillRatePercent, RewardFactor,"
            " TimeFactor, CooldownFactor), a probability and an interval for a sector effect, a price range for the traders"
            " (Min and Max Offer and Request PricePercent), or a flat value (a relocation price with steps).",
            "Presets select a level per setting (Presets: Easy, Normal, Hard and Classic); Easy sets almost nothing, so it"
            " leaves the levels at their first entry. PointsNeeded gives three totals (Normal, Hard, Classic) that the"
            " points of a custom choice are measured against (inferred).",
            "Difficulty values live in other assets too: the dominance difficulty of each industry (DominanceDifficulty,"
            " 5), MilitaryDifficulty (13), the event sessions' three levels (SessionEventDifficluty) and the supply level"
            " of the distribution centers and the residents (the lists ValidForDifficultyDCOutput, 27, and"
            " ValidForDifficultyWorkforce, 33: Plenty, Medium, Spare or Sparse).",
            "A game can raise a setting after it started: DifficultyUpgradePermission (4: two from 'dlc03', one each from"
            " 'fcp02' and 'fcp02b') lists the settings that may be raised (20 entries in all; the 'FCP3' asset: Workforce,"
            " Consumption, SatisfactionInfluencesTaxes, DominanceShareBonus) with a text; the assets are Locked.",
            "The difficulty is also a condition: ConditionCorporationDifficulty (Classic or Hard, 68 places: the dominance"
            " competitors' quests 25, tutorial quests 21, meta quests 9, achievements 6) gates what a quest or an"
            " achievement asks. A selection frame shows the settings with their info tips; each setting has a description"
            " text and, for most, an info tip.",
            "A switch is a setting with two levels named Off and On (relocation, destructible ships, inactive costs,"
            " pickup quests, permanent sector effects): the level's effect is only in the fields beside its name, and the"
            " names are shared texts (Plenty, Medium, Spare and the others are one text each).",
        ),
    ),
)
