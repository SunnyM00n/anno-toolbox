"""The unlocks and progress system in 2205's reference sheet: the Locked block, the progress and intermediate levels and
the triggers that unlock assets. Nothing here was run in the game (docs/reference/asset-patterns.md, "Anno 2205")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "unlocks-progress",
        "unlocks",
        "Unlocks and progress: the Locked block, the progress levels, the intermediate levels and the corporation's, "
        "the triggers that unlock assets and the unlock tree",
        features=(
            SSelector("ProgressLevel"),
            SSelector("IntermediateLevel"),
            SSelector("IntermediateLevelCorporationUnlock"),
            SSelector("Trigger"),
            SSelector("DifficultyUpgradePermission"),
        ),
        ui_features=(SSelector("MenuFrame"),),
        tags=(
            "Locked",
            "DefaultLockedState",
            "Unpackable",
            "AccountwideLock",
            "DLCDependency",
            "TriggerCondition",
            "TriggerActions",
            "SubTriggers",
            "AutoRegisterTrigger",
            "AutoSelfUnlock",
            "UnlockTreeVisualization",
            "UnlockTreeInfotipVisualization",
            "ParseConditionsAndActions",
            "CorporationUnlockTrigger",
            "UnlockAssets",
            "NeededUnlock",
            "UnlockGUID",
            "=ActionUnlockAsset",
            "=ConditionPlayerCounter",
            "=ConditionEvent",
            "=ConditionAlwaysTrue",
            "=CorporationLevel",
        ),
        movies=(r"CorporationUnlockTree|CorporationProgress|CorporationScore|PopulationPromotion",),
        kinds=("meta-progress", "meta-trigger"),
        facts=(
            "A lock is the Locked block: DefaultLockedState (locked unless set), Unpackable (an asset that unlocks into a"
            " package), AccountwideLock (the unlock is kept for the account, not the session) and DLCDependency. 2205's"
            " building, good, module, research and population assets carry it.",
            "A ProgressLevel (73) is a named token with only the Locked block (for example the pre-order ship and the"
            " headquarters skin, locked for the account).",
            "An IntermediateLevel (71) is a trigger that unlocks assets: its condition (a player counter such as the"
            " population by level or the corporation's level) and an ActionUnlockAsset that names the assets;"
            " AutoRegisterTrigger and AutoSelfUnlock start it, UnlockTreeVisualization draws it in the unlock tree.",
            "The corporation's own levels (IntermediateLevelCorporationUnlock, 45) are the same with the counter"
            " CorporationLevel and an account-wide effect.",
            "Triggers (Trigger, 173) are the general form: a condition, sub-triggers and a list of actions (ActionUnlockAsset"
            " in 86 of them); quests, achievements and pools carry the same TriggerCondition (3,342 places).",
            "A building's unlock tree row is its UnlockTreeInfotipVisualization block; a factory's module slots open by"
            " intermediate level (building-modules); a menu frame (MenuFrame, 8) unlocks a part of the interface.",
            "DifficultyUpgradePermission lists the difficulty settings a pack lets the player raise later.",
        ),
    ),
)
