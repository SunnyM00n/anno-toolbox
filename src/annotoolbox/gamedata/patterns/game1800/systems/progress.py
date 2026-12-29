"""The unlocks, the construction AI, the effect items and the world systems the games share
(docs/system-patterns-1800.md, "The shared systems"). Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "unlocks-progress",
        "unlocks",
        "Unlocks and progress: the progress levels, the feature unlocks and what a lock holds back",
        features=(
            SSelector("FeatureUnlock"),
            SSelector("UnlockableAsset"),
            SSelector("ProgressLevel"),
            SSelector("ProgressBalancing"),
        ),
        tags=("Locked", "UnlockAssets", "LockAssets", "UnlockNeeded", "ProgressLevelLevelUp"),
        kinds=("progress-unlock",),
        facts=(
            "A lock is a Locked block on the asset (9,383 assets); a FeatureUnlock or an UnlockableAsset lists the assets it"
            " opens (UnlockAssets) and a progress level raises when the residents are numerous enough (ProgressLevelLevelUp).",
            "There is no tech tree: research here is the research centre's crafting.",
        ),
    ),
    SSystem(
        "construction-ai",
        "ai",
        "Construction AI: the AI's balancing, the construction categories and the placement scores",
        features=(
            SSelector("ConstructionAIFeature"),
            SSelector("GlobalConstructionAIBalancing"),
            SSelector("ConstructionCategory"),
            SSelector("PlacementScore"),
        ),
        tags=("ConstructionAI", "MilitaryAI", "PlacementScore", "AIDropPositiveOwn"),
        kinds=("feature-construction",),
        facts=(
            "The AI builds by category (ConstructionCategory, 210) and scores the places for a building (PlacementScore, 46);"
            " a military AI block sits on the participants' ships (MilitaryAI).",
        ),
    ),
    SSystem(
        "items-and-effects",
        "items",
        "Items and effects: the quest items, the special actions, the effect containers and the buffs that forward effects",
        features=(
            SSelector("QuestItem"),
            SSelector("ItemSpecialAction"),
            SSelector("ShipSpecialist"),
            SSelector("ItemEffectTargetPool"),
            SSelector("EffectContainer"),
            SSelector("TownhallBuff"),
            SSelector("GuildhouseBuff"),
            SSelector("HarbourOfficeBuff"),
            SSelector("VehicleBuff"),
            SSelector("ForwardBuff"),
            SSelector("FestivalBuff"),
            SSelector("CultureBuff"),
        ),
        tags=("ItemAction", "ItemEffect", "EffectForward"),
        kinds=("item-quest", "effect-container", "buff-forward", "buff-other"),
        facts=(
            "An item acts through an ItemAction (1,660 assets) on the targets of an ItemEffect; a buff is an asset by the"
            " building it affects, and a ForwardBuff passes an effect on to the buildings that depend on the first.",
            "The items themselves are listed by the building that holds them in items-by-building.",
        ),
    ),
    SSystem(
        "world-and-sessions",
        "world",
        "World and sessions: the sessions, the islands and their map templates, the world map and the engine settings",
        features=(
            SSelector("RandomIsland"),
            SSelector("MapTemplate"),
            SSelector("Island"),
            SSelector("MapGenerator"),
            SSelector("SessionModerate"),
            SSelector("SessionSouthAmerica"),
            SSelector("SessionArctic"),
            SSelector("SessionModerateRandom"),
            SSelector("SessionMeta"),
            SSelector("WorldMap"),
            SSelector("WorldMapConfig"),
            SSelector("AssetPool"),
            SSelector("River"),
            SSelector("Lake"),
            SSelector("Coastline"),
            SSelector("StaticBlockingObject"),
            SSelector("StaticEventBlockingObject"),
            SSelector("WalkableObject"),
            SSelector("RemovableWaterBlocker"),
            SSelector("Camera"),
            SSelector("CameraSequence"),
            SSelector("CameraSequenceMarker"),
            SSelector("CameraSettings"),
        ),
        tags=(
            "IslandType",
            "IslandRegion",
            "IslandDifficulty",
            "MapTemplate",
            "IslandSize",
            "SessionOrRegion",
            "MinimapToken",
        ),
        kinds=(
            "world-island",
            "world-session",
            "world-map",
            "world-blocker",
            "world-camera",
            "feature-engine",
            "feature-config",
        ),
        facts=(
            "A session is an asset per region (SessionModerate, SessionSouthAmerica, SessionArctic, SessionMeta); the islands"
            " a map is made of are RandomIsland assets (187) that a MapTemplate (67) places.",
            "The island files and the map template files are not assets: the sheet reads the assets only. The blocking objects"
            " that keep the player out (StaticBlockingObject, 11 with the walkable and water blockers) and the cameras and"
            " their sequences (16) are map objects of a session.",
        ),
    ),
)
