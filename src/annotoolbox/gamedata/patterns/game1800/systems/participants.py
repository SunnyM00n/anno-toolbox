"""The participants and diplomacy system of 1800's reference sheet: the profiles of the player, the AI rivals, the traders,
the pirates and the narrators, their messages and the diplomacy they run (docs/reference/asset-patterns.md, "Anno 1800").
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "participants-and-diplomacy",
        "participants",
        "Participants and diplomacy: the profile templates of every kind of participant, the message sets that speak for "
        "them, the diplomacy configuration and the AI blocks",
        features=(
            SSelector("Profile_1stParty Human"),
            SSelector("Profile_1stParty_Scenario_Narrator"),
            SSelector("Profile_2ndParty"),
            SSelector("Profile_3rdParty"),
            SSelector("Profile_3rdParty_Queen"),
            SSelector("Profile_3rdParty_Pirate"),
            SSelector("Profile_3rdParty_ItemCrafter"),
            SSelector("Profile_Virtual_NeverOwnsObjects"),
            SSelector("PaMSy_Base"),
            SSelector("DiplomacyBalancing"),
            SSelector("ParticipantRepresentationFeature"),
            SSelector("DiplomacyNewsTracker"),
        ),
        ui_features=(SSelector("DiplomacyMenu"),),
        tags=(
            "Profile",
            "ParticipantMessages",
            "MessageTriggers",
            "ParticipantMessageObject",
            "Diplomacy",
            "DiplomacyAI",
            "DiplomacyActionBalancing",
            "DiplomacyConfig",
            "MaxNegativeCredits",
            "MaxAIPayment",
            "CeaseFire",
            "ActionThreats",
            "NonAttack",
            "CooldownAfterAction",
            "DefaultReputation",
            "ReputationChangeCalculation",
            "GiftBalancing",
            "RepeatableActionBalancing",
            "InitialRelation",
            "AutomaticDiscovery",
            "IsDiscoveredOnStart",
            "VisibleInDiplomacy",
            "DiplomacyOffer",
            "DiplomacyOfferAlliance",
            "DiplomacyOfferCeasefire",
            "DiplomacyOfferThreat",
            "DiplomacyRequestSupportFleet",
            "DiplomacyMemoryCorrectionNegative",
            "ConditionReputation",
            "ActionAddReputation",
            "ConstructionAI",
            "MilitaryAI",
            "ProfileCounter",
            "Interaction",
            "DropReactionConfig",
            "ThirdParty",
            "KontorOwner",
            "ExpeditionUser",
            "MetaBuffHandler",
            "UniqueBuildingHandler",
            "ItemTransferHandler",
            "Highscore",
            "HideLodesAndFertilities",
            "DiplomacyNews",
            "DiplomacyButtonPrecheck",
            "DiplomacyStateTexts",
        ),
        kinds=("participant-profile", "feature-military", "ui-scene", "newspaper-tracker"),
        facts=(
            "A participant is a profile asset (257 in 15 templates): the human player (Profile_1stParty Human, 8), the scenario"
            " narrator (4), the AI rival (Profile_2ndParty, 15), the third parties (11 plain, the queen's traders 21, item"
            " crafters 7, pirates 3 and others), and 55 virtual profiles that own no objects (advisors, narrators).",
            "The profile is a block set: a rival has Diplomacy, ConstructionAI, MilitaryAI, ParticipantMessages, MetaInfluence,"
            " BuyShares, Interaction (drop reactions) and the handlers (kontor owner, buffs, unique buildings, counters); a"
            " trader has only the profile, the third-party flag, the interaction and a diplomacy start relation.",
            "Messages: ParticipantMessages/MessageTriggers is a map from a situation to reactions (241 assets hold one); 107"
            " PaMSy_Base assets are the shared message sets of a character (alliance"
            " and treaty offers, threats, declare war, support fleet requests, idle messages, a takeover).",
            "Diplomacy: DiplomacyBalancing (one asset) holds the credits, the AI payment limit, the cease fire, the"
            " threats, non-attack and cooldowns; a profile's Diplomacy block holds the action balancing (38), reputation"
            " calculation and gift balancing (28), a default reputation (11), an initial relation (48) and the AI's"
            " memory corrections (47); a scene and a news tracker show it.",
            "Many quests test and change the reputation (33 conditions, an action), and the military takeover reacts through the"
            " message sets (see the hostile takeover).",
        ),
    ),
)
