"""2070's look's light: the sun, ambient, sky and mood of the island's light set, and the light seen under water, read
from the game's ``ambientmap.xml`` (``sources.ambient2070``); the copied table where there are no game files. No Qt.

``read(tree, source)`` is the entry, a ``SLook2070``; ``render.light.light`` takes it through the view's options
(island-editor-view "Looks").
"""

from __future__ import annotations

from dataclasses import dataclass

from ..sources import ambient2070
from ..sources.overlay import by_folder

# the area an island lies in when its map names none, above and under water (shader-compile.md "2070's sea in the
# island view")
AREAS = ("NorthIsland", "Underwater_Island_North")
Vec = tuple[float, ...]


@dataclass(frozen=True)
class SLook2070:
    """One light set as the look takes it: colours times their power in gamma space; ``mood``'s alpha as stored;
    ``underwater_light`` the open sea's sun, the light from above that 2070's under-water haze takes."""

    sun: Vec
    ambient: Vec
    elevation_deg: float
    zenith: Vec
    horizon: Vec
    fall_off: float
    mood: Vec
    underwater_light: Vec


# [F] without game files: ``North``'s first variant and ``Underwater_Void``'s sun, copied on 2026-12-08
LOOK2070 = SLook2070(
    sun=(1.507, 1.235, 1.021),
    ambient=(0.612, 0.772, 0.788),
    elevation_deg=47.9,
    zenith=(0.246, 0.464, 0.594),
    horizon=(0.672, 1.301, 1.483),
    fall_off=9.792,
    mood=(0.877, 0.867, 0.819, 0.2),
    underwater_light=(3.5, 3.5, 3.5),
)


def area_of(source: str) -> str:
    """The ambient area of an island file (``source``: its path in the install): its map names none, so the engine
    puts it in the area of its kind, above or under water (``AREAS``)."""
    return by_folder(source, "underwater", AREAS)


def island_setting(ambient: ambient2070.SAmbientMap, source: str) -> ambient2070.SSetting:
    """The island file's light set: its area's, first variant (the best ecology: an island in the editor has none of
    its own [O]); ``KeyError`` names a missing area or set."""
    return ambient.setting(ambient.area(area_of(source)).setting)


def read(tree, source: str) -> SLook2070:
    """The look of the island file ``source`` from the install ``tree`` (``island_setting``); ``KeyError`` names a
    missing area or set."""
    ambient = ambient2070.read(tree)
    setting = island_setting(ambient, source)
    open_sea = ambient2070.SET_NAMES["void"]
    if open_sea not in ambient.sets:
        raise KeyError(f"no set {open_sea!r} in the ambient map")
    return SLook2070(
        sun=setting.sun,
        ambient=setting.ambient,
        elevation_deg=setting.sun_elevation,
        zenith=setting.zenith,
        horizon=setting.horizon,
        fall_off=setting.atmosphere.horizon_fall_off,
        mood=(*setting.mood, setting.mood_color[3]),
        underwater_light=ambient.setting(open_sea).sun,
    )
