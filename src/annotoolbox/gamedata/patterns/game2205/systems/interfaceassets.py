"""The interface-asset system of 2205's reference sheet: the icons, cursors, minimap dots and frames the movies use.

An icon, a cursor and a minimap dot are assets that name a picture; a frame is the asset of a screen
(docs/system-patterns-2205.md, "What no system covers yet"). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "interface-assets",
        "interface",
        "The icons, the mouse cursors, the minimap dots and the frames of the screens",
        features=(
            SSelector("Icon"),
            SSelector("MouseCursor"),
            SSelector("MinimapDot"),
            SSelector("GeneratedFrame"),
            SSelector("EndgameActivationFrame"),
            SSelector("PopupSharesResultFrame"),
            SSelector("StrategicViewFrame"),
            SSelector("InfoBarFrame"),
            SSelector("CorporationAchievements"),
            SSelector("WorldMarketFrame"),
            SSelector("CorporationDifficultySelectionFrame"),
            SSelector("ObjectmenuCentralTechUnit"),
            SSelector("ObjectmenuCentralTechUnitReactor"),
            SSelector("ObjectmenuHQFrame"),
            SSelector("ObjectmenuLaboratoryFrame"),
            SSelector("ObjectmenuMonumentFrame"),
            SSelector("ObjectmenuProductionFrame"),
            SSelector("ObjectmenuProjectFrame"),
            SSelector("ObjectmenuResidenceFrame"),
        ),
        kinds=("ui-icon", "ui-cursor", "ui-minimap-dot", "ui-frame"),
        facts=(
            "An icon (Icon, 95), a mouse cursor (MouseCursor, 49) and a minimap dot (MinimapDot, 38, with its token"
            " settings) are assets that name a picture; the movies and the objects refer to them by GUID.",
            "A frame is a generated screen (GeneratedFrame, 14): a list of values by template (FrameValueString,"
            " FrameValueTextAsset, FrameValueAsset, FrameValueBoolean, FrameValueInteger), each with a value name and a"
            " path of the movie's own field it is written to. The object menus (Objectmenu...Frame, 8), the world market"
            " and the difficulty selection are assets of one block each.",
            "The movies that show a frame are in the system's movies; how a movie lays out its parts is the interface"
            " table's (docs/ui/2205/element-patterns.md).",
        ),
    ),
)
