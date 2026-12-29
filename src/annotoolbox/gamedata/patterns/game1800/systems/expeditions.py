"""The expedition system of 1800's reference sheet: the expeditions a ship sails, their decisions, options, events,
threats and trades, the ship and item attributes that decide them and the overview.

(docs/reference/asset-patterns.md, "Anno 1800".)
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "expeditions",
        "expeditions",
        "Expeditions: the feature, the expeditions and their slots, events and event pools, decisions, options and map "
        "options, threats, bribes and trades, the attributes of ships and items that decide them and the overview",
        features=tuple(
            SSelector(template)
            for template in (
                "ExpeditionFeature",
                "Expedition",
                "ExpeditionSlot",
                "ExpeditionEvent",
                "ExpeditionEventPool",
                "ExpeditionDecision",
                "ExpeditionOption",
                "ExpeditionMapOption",
                "ExpeditionThreat",
                "ExpeditionTrade",
                "ExpeditionBribe",
            )
        ),
        ui_features=(SSelector("ExpeditionOverviewScene"),),
        tags=(
            "ExpeditionAttribute",
            "ExpeditionAttributes",
            "BaseMorale",
            "ItemRegions",
            "ItemDifficulties",
            "ExpeditionType",
            "ShipPerks",
            "EventList",
            "FillEventPool",
            "Threats",
            "MoraleAmounts",
            "OptionThresholds",
            "ExpeditionTargetSession",
            "StartDecision",
            "FollowupDecisions",
            "OptionAttribute",
            "IsFavorableOption",
            "EndExpedition",
            "ChangeMorale",
            "InsertEvent",
            "EventRarity",
            "SpecialExpeditionsSlot",
            "AvailableGoods",
            "SuccessChance",
            "AttributeImpactOnStartMorale",
            "ThreatImpactOnEventRarity",
            "ExpeditionDistribution",
            "ExpeditionStarted",
            "ExpeditionSuccess",
            "ExpeditionFailure",
            "ConditionQuestExpedition",
            "CheckedExpeditionStates",
            "RequestedExpedition",
            "ConditionExpeditionFinished",
            "ExpeditionSolved",
            "ExpeditionFailed",
            "ExpeditionReturnedEarly",
            "ExpeditionUser",
            "PerkAirship",
        ),
        kinds=(
            "expedition-expedition",
            "expedition-decision",
            "expedition-option",
            "expedition-event",
            "expedition-other",
            "quest-objective-other",
        ),
        facts=(
            "An expedition is data in a chain: an Expedition asset (200: category, region, difficulty, the list of events,"
            " a pool that fills it, threats, the pauses between events, the reward or the session it unlocks, the map) over"
            " ExpeditionEvent assets (120: a region filter, a rarity weight, a threat it belongs to, a start decision), each"
            " opening an ExpeditionDecision (2,243) whose ExpeditionOption entries (1,358) lead to follow-up decisions.",
            "Morale is the account: a ship's equipment adds to the start morale through ExpeditionAttribute (on ships, guild"
            " house, town hall and culture items and on goods: about 2,350 assets, with BaseMorale and the attributes it adds),"
            " an option names the attribute whose amount changes its outcome (OptionAttribute), a decision can change the"
            " morale or end the expedition, and a threat says which attributes counter it (ExpeditionThreat, 8).",
            "Trade and bribe: ExpeditionTrade (11 trades and 32 bribes) holds the goods and items on offer, the follow-up option"
            " on success and on failure and the success chance, which depends on the offered prices.",
            "Slots and the feature: ExpeditionSlot (12) says which expeditions fit a region and lists the special ones that unlock"
            " a session; ExpeditionFeature (1) holds the event limits per difficulty, the attribute impact on the start morale, the"
            " threat impact on event rarity, the morale ranges, the feed option, the end videos and the switch for the whole"
            " feature. Map options (43) place the options on the map and draw the path.",
            "Who reads it: quests ask for an expedition (A7_QuestExpedition, ConditionQuestExpedition), the player counters count"
            " solved, failed and early-returned expeditions, the newspaper has articles for started, successful and failed ones"
            " and the overview scene is the interface (tabs, prepare, start, discard, the trade slots).",
        ),
    ),
)
