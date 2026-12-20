"""The diplomacy system of the reference sheet: the relations between participants, the actions, the reasons that move
a relation and the panels (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "diplomacy",
        "diplomacy",
        "Diplomacy: the states and treaties between participants, the actions a player or an AI takes, the reasons and "
        "impacts that move a relation, the conversations and the reputation",
        features=(
            SSelector("DiplomacyBalancing"),
            SSelector("DiplomacyReason"),
            SSelector("DiplomacyImpactTendency"),
            SSelector("DiplomacyImpactReputationCost"),
            SSelector("DiplomacyImpactMoneyCost"),
            SSelector("DiplomacyConversation"),
            SSelector("DiplomacyParticipantGroup"),
            SSelector("DiplomacyActionGroup"),
            SSelector("DiplomacyTreatyAction"),
            SSelector("DiplomacyBreakAction"),
            SSelector("DiplomacyRenewAction"),
            SSelector("DiplomacyWarAction"),
            SSelector("DiplomacyActionGift"),
            SSelector("DiplomacyLoanAction"),
            SSelector("DiplomacyRansomAction"),
            SSelector("DiplomacySubjugationAction"),
            SSelector("DiplomacySpecialAction"),
            SSelector("UIConfigDiplomacy"),
            SSelector("ReputationFeature"),
        ),
        ui_features=(
            SSelector("DiplomacyScene"),
            SSelector("WarDeclarationScene"),
            SSelector("ReputationScene"),
        ),
        tags=(
            "Diplomacy",
            "DiplomacyMessages",
            "DiplomacyImpact",
            "DiplomacyAction",
            "ConditionDiplomacyState",
            "ConditionDiplomacyStateChanged",
            "ConditionDiplomacyActionResolved",
            "ConditionQuestDiplomacy",
            "ActionForceDiplomacyRelation",
            "ActionExecuteDiplomacyAction",
            "RequiredDiplomacyState",
            "DefendAlly",
            "MaxDefendAllyRatio",
            "TreatyActionToBreak",
            "TreatyActionToRenew",
            "VictoryConditionDiplomacy",
            "BreakOnWar",
            "WelcomeMessagesPeace",
        ),
        lua=(r"Diplomacy", r"Reputation"),
        kinds=(),
        facts=(
            "One balancing asset (DiplomacyBalancing, component DiplomacyConfig) holds the system: the actions by name"
            " (DiplomacyActions/DeclareWar/Action, DeclareFeud, ConsulSubjugate, ...), the states and sub-states (the"
            " treaties), the notifications, the alliance names and icons, and the times between interventions.",
            "An action is an asset of ten templates (treaty 6, break 3, renew 2, war 2, gift 3, loan 6, ransom 1,"
            " subjugation 2, special 5, group 4), all with a DiplomacyAction component: its type, its texts and info"
            " tip and an optional UnlockTrigger (a TechFeatureUnlock). A treaty action names the state it leads to"
            " (Alliance, DefensivePact, Peace), the states it may start from and the governor decision that accepts it.",
            "A relation moves through reasons: a DiplomacyReason (1,217) has one of eight reason types (quest"
            " condition 591, composition of other reasons 320, action resolved 118, always true 83, treaty 55, ladder 14,"
            " participant 11, game event 3), says who it is checked against (Human, SecondParty, ThirdParty) and may"
            " need an unlock (RequiredUnlock, 542: an UnlockableAsset mostly).",
            "A reason's weight is an impact: DiplomacyImpactTendency (975), ...ReputationCost (70) and ...MoneyCost (4)"
            " hold a value per action, by its name (RequestTradeTreaty, RequestAllianceTreaty, DeclareWar, MakePeace,"
            " MakeWhitePeace, ...) with an optional text for each; an impact may wait for another to decay"
            " (WaitForImpactToDecay).",
            "A participant takes part through its Diplomacy block (the rival, the third parties, the emperor and the"
            " human) and its DiplomacyMessages; the 17 DiplomacyParticipantGroup assets group participants. The same"
            " word Diplomacy is also a currency of the traders' reroll costs: the block's path tells them apart.",
            "Quests, story lines, items and functions ask for a state (ConditionDiplomacyState, 192 assets); a sequence"
            " can force a relation (ActionForceDiplomacyRelation) or run an action (ActionExecuteDiplomacyAction); the"
            " rival's military AI reads the alliance (DefendAlly).",
            "The panels are three scene assets (DiplomacyScene, WarDeclarationScene, ReputationScene) over the Lua"
            " classes of the diplomacy manager, its actions, its impacts and the participants' data.",
        ),
    ),
)
