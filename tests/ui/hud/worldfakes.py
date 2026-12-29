"""Stand-ins for the world overlays' tests: contracts, the fake install's prototypes with the converters' layout versions,
the field table, 2070's multiselection dialog and the bindings of a written widget file."""

from tests.ui.uifakes import CLASS
from tests.ui.uifakes import SCHEMA
from tests.ui.uifakes import ext
from tests.ui.uifakes import ui_node

from annotoolbox.formats import phoenix, phoenixedit, phoenixread
from annotoolbox.sources.overlay import CSourceTree
from annotoolbox.uiengine.gamedata import CFieldTable

BAR = "data/config/gui/backgrounds/prototype/objectmenu_frames/ships/ships_multiselection_healthbar.bkg"
ITEM_CLASS = phoenix.ref_bytes("8f8600a5", "99999999-2222-3333-4444-555555555555")
NAMES = {
    0x11: "HPDataBase", 0x12: "SceneData", 0x13: "UnitBannerSceneDataBase", 0x14: "IsLost", 0x15: "UnitIcon",
    0x16: "IsLowMorale", 0x17: "BannerColor", 0x18: "SubtitlesData", 0x19: "IsBgVisible", 0x1A: "Subtitle",
    0x1B: "Speaker", 0x1C: "SubtitlesColor", 0x1D: "BgOpacity", 0x1E: "IsSubtitleTop", 0x1F: "IsConstructionBarExpanded",
    0x20: "SubtitlesSize", 0x21: "StartVideo", 0x22: "StopVideo", 0x23: "PauseVideo", 0x24: "ResumeVideo",
    0x25: "DynamicVideo", 0x26: "IsLoading", 0x27: "VideoFinished", 0x30: "AnimCompleted", 0x31: "Close",
    0x32: "IsFocused", 0x33: "FocusedIndex", 0x34: "OnRelease", 0x35: "ShowCompleted", 0x36: "HideCompleted",
}  # fmt: skip


