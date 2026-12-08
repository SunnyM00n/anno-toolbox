"""The light of a frame: the sun, ambient, sky, fog and finish of the chosen look - the editor's (its sky and fog
follow the Light / Dark theme, ``viewcolors``), the game's (``render.gamelook``) or 2070's. ``light(opts, size)``
is the entry; ``desktoprender`` hands the answer to its shaders. No Qt.
"""

from __future__ import annotations

import math

import numpy as np

from . import viewcolors
from .light2070 import LOOK2070

SUN_EDITOR = np.array([120.0, 200.0, -80.0]) / np.linalg.norm([120.0, 200.0, -80.0])  # [O] the editor look's sun


def srgb_hex(packed: int) -> tuple[float, float, float]:
    """A colour as written (#rrggbb) in linear light."""
    return tuple((((packed >> k) & 255) / 255.0) ** 2.2 for k in (16, 8, 0))


def lin(color) -> tuple:
    return tuple(float(component) ** 2.2 for component in color)


def light(options, size_tiles: float) -> dict:
    """The sun, ambient, sky, fog and frame finish of the look ``opts`` (``SViewOptions``) chooses, for an island
    ``size_tiles`` tiles wide."""
    flat = np.array([SUN_EDITOR[0], 0, SUN_EDITOR[2]])
    flat /= np.linalg.norm(flat)
    if options.look2070 or options.underwater:
        old = options.light2070 or LOOK2070
        elevation = math.radians(old.elevation_deg)
        amb, sun = lin(old.ambient), lin(old.sun)
        under = {"uwLight": old.underwater_light, "uwCaustics": float(options.caustics)} if options.underwater else {}
        return {
            **under,
            "sunDir": (flat[0] * math.cos(elevation), math.sin(elevation), flat[2] * math.cos(elevation)),
            "sunColor": tuple(
                sun_channel - ambient_channel for sun_channel, ambient_channel in zip(sun, amb, strict=True)
            ),
            "ambientMode": 2,
            "flatAmbient": amb,
            "sky": (2, lin(old.zenith), lin(old.horizon), old.fall_off),
            "fogColor": lin(old.horizon),
            "mood": old.mood,
            "finish": 2,
            "exposure": 1.0,
        }
    if options.game_light:
        from . import gamelook

        look = gamelook.look()
        elevation = math.radians(look["sun_elevation"])
        harmonics = [
            tuple(-value for value in row) if k in (3, 4, 7) else tuple(row) for k, row in enumerate(look["sky_sh"])
        ]
        return {
            "sunDir": (flat[0] * math.cos(elevation), math.sin(elevation), flat[2] * math.cos(elevation)),
            "sunColor": tuple(look["sun_diffuse"]),
            "ambientMode": 1,
            "sh": harmonics,
            "shFactor": look["ambient_factor"],
            "sky": (1, tuple(look["sky_zenith"]), tuple(look["sky_horizon"]), 3.0),
            "fogColor": tuple(look["sky_horizon"]),
            "finish": 1,
            "exposure": look["exposure"],
        }
    colors = viewcolors.palette(options.scheme)
    return {
        "sunDir": tuple(SUN_EDITOR),
        "sunColor": tuple(channel * 2.6 / math.pi for channel in srgb_hex(0xFFF0D8)),
        "ambientMode": 0,
        "hemiSky": srgb_hex(0xDFEFFF),
        "hemiGround": srgb_hex(0x4A4036),
        "envLight": 0.4,  # a room-like environment light: models take it whole, the ground a third
        "envGround": 0.35,
        "sky": (0, lin(colors["sky_top"]), lin(colors["sky_horizon"]), 1.0),
        "skyBelow": lin(colors["sky_below"]),
        "fogColor": lin(colors["fog"]),
        "finish": 0,
        "exposure": 1.05,
        "fog": (size_tiles * 1.6, size_tiles * 4),
    }
