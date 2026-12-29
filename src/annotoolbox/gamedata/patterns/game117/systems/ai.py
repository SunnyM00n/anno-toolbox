"""The AI player systems of the reference sheet: the participants, the construction AI, the military AI and the
diplomacy AI's blocks (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "participants",
        "ai",
        "Participants: the profile assets of everyone who plays or owns something (the human, the rival, the traders, "
        "the pirate, the emperors, the narrative characters), their blocks and their colors",
        features=(
            SSelector("Participant 2ndParty (Rival)"),
            SSelector("Participant 3rdParty"),
            SSelector("Participant 3rdParty Emperor"),
            SSelector("Participant 3rdParty Pirate"),
            SSelector("Participant 3rdParty NoTrader NoInteraction NoDiplomacy"),
            SSelector("Participant Human"),
            SSelector("Participant Campaign Placeholder"),
            SSelector("Participant Narrative Character (Can Not Own Objects)"),
            SSelector("Participant3rdPartySectorProject"),
            SSelector("ParticipantColor"),
            SSelector("ParticipantRepresentationFeature"),
        ),
        tags=(
            "Participant",
            "ThirdParty",
            "IslandOwner",
            "ParticipantMessageObject",
            "ParticipantMessages",
            "ParticipantMessageArcheType",
            "TechHandler",
            "UniqueBuildingHandler",
            "Trader",
            "Pirate",
            "Emperor",
            "PlayerCounter",
            "ParticipantUIColor",
            "ParticipantInGameColor",
            "PopulationParticipant",
            "EmperorParticipant",
            "EnlargedAdditionalPreplacedParticipants",
        ),
        lua=(r"Participant", r"MPSlotRival"),
        kinds=("world-participant-trader", "world-participant-rival", "world-participant-pirate", "actor-pamsy-base"),
        facts=(
            "A participant is a profile asset whose template says its kind: one rival (2ndParty), seven traders"
            " (3rdParty), three emperors, one pirate, one human, a campaign placeholder, six that own nothing and trade"
            " nothing, 39 narrative characters that own no objects, and one sector-project participant.",
            "The blocks tell what a participant does: IslandOwner (it owns islands), Trader and ContractProvider (it trades"
            " and offers contracts), Interaction (the interaction dialog), Diplomacy, MilitaryAI, ConstructionAI (the rival"
            " only), TechHandler and UniqueBuildingHandler (the human and the rival), PlayerCounter.",
            "A trader's ItemTrader flag and its ItemRewards, ItemSlotUnlocks and reroll costs make it an item trader (see"
            " items).",
            "A participant's color is a ParticipantColor asset (27) with a UI color and an in-game color.",
        ),
    ),
    SSystem(
        "construction-ai",
        "ai",
        "Construction AI: how the rival builds its cities (the global balancing of placement scores, the construction "
        "categories and stamps, the rival's own rules)",
        features=(
            SSelector("ConstructionAIFeature"),
            SSelector("GlobalConstructionAIBalancing"),
            SSelector("ConstructionCategory"),
            SSelector("ConstructionStampCategory"),
        ),
        tags=(
            "ConstructionAI",
            "EconomyRules",
            "DesiredMoneyRatio",
            "TradeRules",
            "TradeShipRatio",
            "OptionalNeeds",
            "TargetNeedSupply",
            "MilitaryMaintenanceFactor",
            "LookAndFeel",
            "PreferredPatron",
            "CrafterConfiguration",
            "PlacementScoreTypes",
            "DefenseByAIFactor",
        ),
        lua=(r"ConstructionAI", r"CAIConstruction"),
        kinds=(),
        facts=(
            "The rival's ConstructionAI block holds its rules: the desired money ratio by progress level (early game to end"
            " game), the trade-ship ratio per equivalence, the target supply of the optional needs per region, the"
            " maintenance factors.",
            "GlobalConstructionAIBalancing (one asset) names a placement score asset per sort of placement (a cultural"
            " compound or module, city residence and its upgrade and move, public buildings, harbors and their defense,"
            " farms and the other production); a ConstructionCategory (98) is a building list with an icon, and a"
            " ConstructionStampCategory (3) is the same sort of category for stamps.",
            "The rival's LookAndFeel block sets its ornaments per region and usage and its preferred patron; 58 buildings"
            " (public services, recruitment, production, harbor warehouses) carry a DefenseByAIFactor that the AI reads.",
        ),
    ),
    SSystem(
        "military-ai",
        "ai",
        "Military AI: the strength levels, attack targets and fleets of the participants that fight (the rival, the "
        "traders, the pirate, the emperors, the human's own land troops)",
        features=(SSelector("GlobalMilitaryAIBalancing"),),
        tags=(
            "MilitaryAI",
            "NavalMilitaryAI",
            "LandMilitaryAI",
            "HumanLandMilitaryAI",
            "StrengthLevels",
            "AttackTargetPrio",
            "AIBehaviorConfig",
            "AggressiveDetectionRadius",
            "AggressiveChaseRadius",
            "ConditionMilitaryAIHasTarget",
            "ConditionMilitaryAIScared",
        ),
        lua=(r"MilitaryAI", r"AIUnit", r"AIMeta"),
        kinds=(),
        facts=(
            "MilitaryAI, NavalMilitaryAI and LandMilitaryAI are blocks of 12 participants (the rival, seven traders, three"
            " emperors and the pirate); the human has its own HumanLandMilitaryAI.",
            "The block's StrengthLevels (inferior, equal, superior) cap the attack, escort, patrol, defense and invasion"
            " ratios by the strength ratio against the opponent, with a budget threshold and an update interval; the attack"
            " targets are a prioritized list (beach, war ship, ...) with conditions, a skip probability and a strength"
            " ratio.",
            "GlobalMilitaryAIBalancing (one asset) holds the behavior configuration shared by all of them; 13 land units and"
            " the pirate kontor unit carry an AggressiveDetectionRadius and 10 an AggressiveChaseRadius, the unit-side"
            " numbers.",
            "A diplomacy reason can ask whether the military AI has a target or is scared"
            " (ConditionMilitaryAIHasTarget, ConditionMilitaryAIScared).",
        ),
    ),
    SSystem(
        "diplomacy-ai",
        "ai",
        "Diplomacy AI: the blocks of participants and diplomacy actions that decide how the computer players answer "
        "(the diplomacy block, the rival behaviours of an action, the participant groups)",
        features=(SSelector("DiplomacyParticipantGroup"),),
        tags=(
            "Diplomacy",
            "DiplomacyMessages",
            "RivalBehaviours",
            "PirateBehaviours",
            "DefaultBehaviour",
            "ActionRivalsCheck",
            "DiplomacyParticipant",
            "ParticipantRelation",
            "ConditionDiplomacyState",
            "RequestNonAggressionTreaty",
        ),
        lua=(r"DiplomacyParticipant", r"DiplomacyEncounter"),
        kinds=(),
        facts=(
            "A participant takes part in diplomacy through its Diplomacy block (19 assets: the rival, the traders, the"
            " emperors, the pirate, the human) and its DiplomacyMessages.",
            "A diplomacy action (treaty, loan, gift, break, ransom) carries RivalBehaviours (or PirateBehaviours for the"
            " ransom) and a DefaultBehaviour: how the computer player answers it; a tendency asset can request a"
            " non-aggression treaty (RequestNonAggressionTreaty).",
            "The reasons, impacts, conversations and the actions themselves belong to the diplomacy system's own page;"
            " this one names only what the AI players read.",
        ),
    ),
)
