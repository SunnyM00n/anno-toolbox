"""The metagame kinds of 2205's asset sheet: achievements, the corporation's unlocks and progress, profiles, decisions, votes."""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "metagame"

KINDS = (
    kind(
        "meta-achievement",
        AREA,
        "an achievement, a store action and the reward of one",
        "Achievement",
        "AchievementReward",
        "UplayAction",
    ),
    kind("meta-store", AREA, "a store product and a store reward", "UplayProduct", "UplayReward"),
    kind("meta-counter-pool", AREA, "a pool of the counters of a player", "PlayerCounterContextPool"),
    kind(
        "meta-progress",
        AREA,
        "a progress level, an intermediate level (also the corporation's) and what unlocks with it",
        "ProgressLevel",
        "IntermediateLevel",
        "IntermediateLevelCorporationUnlock",
        "DifficultyUpgradePermission",
        "MenuFrame",
    ),
    kind("meta-trigger", AREA, "a trigger that fires on a condition", "Trigger"),
    kind("meta-target", AREA, "a target a trigger or a quest points at", "Target"),
    kind(
        "meta-profile",
        AREA,
        "a profile of a person, a trader or a corporation, and the AI's",
        "Profile",
        "Trader",
        "CorporationProfile",
        "AIProfile",
        "ParticipantSlotAssignment",
    ),
    kind(
        "meta-decision", AREA, "a node and a weighted choice of the decision tables", "DecisionNode", "WeightedDecision"
    ),
    kind("meta-vote", AREA, "a voting option and a happy event", "VotingOption", "HappyEvent"),
    kind("meta-dominance", AREA, "a difficulty of the dominance contest", "DominanceDifficulty"),
)
