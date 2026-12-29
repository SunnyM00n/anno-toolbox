"""When the game look's opaque frame can be reused (``render.gamestill``): ``reuse_of`` builds the key of what the
opaque passes read and asks the frame's ``CStill``. Everything that can change the G-buffer, the shadow atlas or the
lit colour is in the key or ends the reuse by its own flag: the camera and size, the light, the options, the nodes and
decals drawn, the objects' draws (``desktopgameobjects.CGameObjects.frame`` hands out the same ones while nothing in
them changed), the edits, and the bake, the pages, the cascades and the sky's chain still settling.
docs/rendering/performance.md.
"""

from __future__ import annotations

import os
import time

import numpy as np

from ..gameframe import SLight
from ..gamelight import SSky
from ..gamestill import light_key


def lighting_of(view_frame) -> tuple[SLight, SSky, float]:
    """The frame's sun and ambient light, its sky, and the clock in seconds, from the view frame's lighting."""
    lighting = view_frame.lt
    sun, sun_color = tuple(lighting["sunDir"]), tuple(lighting["sunColor"])
    ambient = tuple(lighting.get("sh", [(0.0, 0.0, 0.0)] * 9))
    light = SLight(sun, sun_color, tuple(channel * lighting.get("shFactor", 1.0) * 0.886 for channel in ambient[0]))
    return light, SSky(sun, sun_color, ambient, lighting.get("shFactor", 1.0)), float(lighting.get("uwTime", 0.0))


def count_frame(stats: dict, models: list, decals: list, objects, passes) -> None:
    """What the frame drew, into the stats the tests and the status line read."""
    stats["terrain_nodes"] = len(models)
    native_casters = len(passes.native.caster_list) if passes.native is not None else 0  # the terrain's
    stats["terrain_casters"] = len(passes.casters) + native_casters
    stats.update(
        game_objects=objects.instances, game_object_draws=len(objects.gbuffer), objects_native=len(objects.native),
        transparent_native=sum(getattr(model, "m_native", False) for model in objects.transparent),
        cutouts=len(objects.cutouts), cutouts_native=len(objects.native_cutouts), game_object_levels=objects.levels,
    )  # fmt: skip
    stats["game_decals"] = sum(decal.m_count for decal in decals)
    for how in ("detailed", "stored"):
        stats[f"terrain_{how}"] = sum(model.m_kind[0] == how for model in models)


def reuse_of(island, view_frame, size_px: tuple[int, int], options, models: list, decals: list, objects,
             can_keep: bool, has_shadows: bool) -> bool | None:  # fmt: skip
    """None: draw as always (the switch is off, the frame cannot be kept, the scene still settles); False: draw in
    full and keep the opaque frame; True: the kept frame stands in for the opaque passes."""
    still = island.m_frame.m_still
    pages = island.m_pages
    settling = island._m_unbaked or (pages is not None and pages.busy()) or (has_shadows and island._m_is_late)
    # a kept frame dispatches no shading, and the sky's chain steps with the shading (``skynative.CNativeSky._sky``)
    shading = getattr(island, "m_native_shading", None)
    settling = settling or (shading is not None and shading.m_sky.is_running)
    if not getattr(options, "still_frame", True) or not can_keep or settling:
        still.forget()
        return None
    key = (
        np.asarray(view_frame.view).tobytes(),
        np.asarray(view_frame.view_proj).tobytes(),
        tuple(size_px),
        repr(options),
        light_key(view_frame.lt),
        tuple(id(model) for model in models),
        tuple(id(decal) for decal in decals),
        id(objects),
        island.m_edits,
        has_shadows,
    )
    return still.decide(key, time.monotonic(), (*models, *decals, objects))


SCENE_KEY_ENV = "ANNO_ISLAND_SCENE_KEY"  # "0": the clouds' shadow is made every frame (on: only when its inputs change)


def scene_of(island, models: list, decals: list, objects, seconds: float) -> tuple | None:
    """``SPasses.scene``: what the depth the cascades are fitted to is made of besides the camera (the nodes, decals
    and objects drawn, the edits, the view's clock), held by value so a new object is never taken for an old one;
    None when ``SCENE_KEY_ENV`` is ``0``."""
    if os.environ.get(SCENE_KEY_ENV) == "0":
        return None
    return float(seconds), island.m_edits, tuple(models), tuple(decals), objects


def nodes_of(island, view_frame, eye, options) -> list:
    """The terrain's nodes for this frame: the last frame's while the camera, the edits and the island's files stand
    and nothing was settling (the pick is a pure function of those), else picked anew (``CTerrain.nodes``)."""
    terrain, pages = island.m_terrain, island.m_pages
    key = (np.asarray(view_frame.view_proj).tobytes(), tuple(eye), bool(getattr(options, "cull", True)),
           island.m_edits, id(terrain), id(terrain.m_source), getattr(options, "still_frame", True))  # fmt: skip
    settled = not (island._m_unbaked or (pages is not None and pages.busy()))
    last = island.m_nodes
    if settled and last is not None and last[0] == key and getattr(options, "still_frame", True):
        return last[1]
    models = terrain.nodes(eye, island._visible(view_frame.planes))
    island.m_nodes = (key, models, terrain, terrain.m_source)  # the objects beside their ids: an id stays its own
    return models
    return models
