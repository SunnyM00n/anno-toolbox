"""The research and techs system of the reference sheet: the tech tree, its categories and the unlock routes that
other assets read (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "research-and-techs",
        "research",
        "Research and techs: the tech tree and its categories, the feature unlocks that gate buildings, needs and "
        "options, and the conditions and actions that quests, triggers and buffs use to ask for or give an unlock",
        features=(
            SSelector("TechsFeature"),
            SSelector("Tech"),
            SSelector("TechCategory"),
            SSelector("TechFeatureUnlock"),
            SSelector("FeatureUnlock"),
            SSelector("UnlockableAsset"),
            SSelector("UnlockableAssetNamed"),
            SSelector("UnlockNextList"),
            SSelector("UiConfigUnlock"),
        ),
        ui_features=(SSelector("TechTreeScene"), SSelector("NeedsUnlockNotificationScene")),
        tags=(
            "TechHandler",
            "Techs",
            "TechGuid",
            "TechState",
            "ConditionTechResearched",
            "ConditionUnlocked",
            "UnlockNeeded",
            "RequiredUnlock",
            "ActionUnlockAsset",
            "UnlockAssets",
            "UnlockAsset",
            "Unlocks",
            "UnlockReward",
            "KnowledgeNeeded",
            "TechResearchableTrigger",
            "TechVisibilityTrigger",
            "HideAfterResearch",
            "AutoSelfUnlock",
            "UnlockTechAsset",
            "TechOrTechPoolAsset",
            "IsAnyResearchInProgress",
            "IsAnyTechResearched",
            "UnlockToActivateConsumption",
            "ConstructionMenuAdditionalUnlock",
            "ItemSlotUnlocks",
            "AssetUnlocks",
            "ResearchSpeed",
            "RequiredTech",
            "RequiredTechUnlock",
        ),
        lua=(r"Tech", r"Unlock", r"Research"),
        kinds=(),
        facts=(
            "A tech is a Tech asset (249: 30 marked Roman or Celtic by Tech/Culture), listed by a TechCategory (six) in"
            " Techs; the tree's settings (the category order and the three notifications) are one TechsFeature asset.",
            "A tech asks for knowledge (Tech/KnowledgeNeeded, 211) and may carry a trigger for when it can be researched"
            " (TechResearchableTrigger, 81) or seen (TechVisibilityTrigger, 38); what it gives is the list"
            " Tech/Rewards/Unlocks, whose items name an asset pool, a TechFeatureUnlock (the line a part of a feature"
            " shows in the tree), a patron, a unit, a building or a need.",
            "A tech, a TechFeatureUnlock and an UnlockableAsset each carry the Locked component: it is what a lock"
            " is, and an asset that a tech or a quest unlocks is a Locked asset (UnlockableAsset has a scope, Account or"
            " MetaGame, on 12 of its 295).",
            "A FeatureUnlock is a trigger (Trigger and TriggerSetup components over Locked): its conditions ask for a"
            " researched tech (TechState NeighborResearched), a player counter such as the population by level, or"
            " another unlock, and its actions are ActionUnlockAsset (and ActionLockAsset); quests, sequences and"
            " intermediate triggers use the same action (464 assets).",
            "Asking for an unlock is ConditionUnlocked (UnlockNeeded, 244 assets, among them the trigger, function,"
            " story line and feature unlock); 542 diplomacy reasons ask through RequiredUnlock and 47 consumers through"
            " UnlockToActivateConsumption.",
            "A participant holds a TechHandler (the rival, the third parties, the emperor and the human); the rival's"
            " profile names 23 tech pools (ConstructionAI/Unlocks/UnlockTechAsset).",
            "Knowledge is an attribute like belief: buildings, needs, buffs and the city status give or read it"
            " (Knowledge); the research speed is a difficulty value (ResearchSpeed).",
            "The tree's panel is one scene asset (TechTreeScene) over the Lua classes of the tech tree; the unlock"
            " notification of a need is NeedsUnlockNotificationScene. StateChecker, listed with the techs in the first"
            " plan, is a quest component with no tech or unlock condition: it belongs to the quests.",
        ),
    ),
)
