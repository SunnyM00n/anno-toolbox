"""The world and sessions system of the reference sheet: the sessions (regions), their map templates and random islands,
the fertility sets and the difficulty presets, and the island files (docs/reference/asset-patterns.md, "Anno 117").
Nothing here was run in the game."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "world-and-sessions",
        "world",
        "World and sessions: the regions and their sessions, the map templates, the random islands and the island files",
        features=(
            SSelector("SessionModerate"),
            SSelector("Region"),
            SSelector("MapTemplate"),
            SSelector("MapTemplateType"),
            SSelector("RandomIsland"),
        ),
        tags=("SessionOrRegion", "IslandType", "IslandRegion", "IslandDifficulty", "IslandSize", "MinimapToken"),
        kinds=(
            "world-session",
            "world-region",
            "world-map-template",
            "world-map-type",
            "world-random-island",
            "world-island-gamedata",
            "world-island-info",
            "world-island-rd3d",
            "world-template-editor",
            "world-template-gamedata",
            "world-template-info",
        ),
        facts=(
            "A session is a SessionModerate asset (6) with a locked block and a text; a region is a Region asset (4); the"
            " map templates (38) have a type (6) and the random islands (74) are the pieces a template fills.",
            "The files of an island (the gamedata, the info and the 3D file, 146 islands) and of a template (51) are not"
            " assets: the sheet reads them as files of their own.",
        ),
    ),
)
