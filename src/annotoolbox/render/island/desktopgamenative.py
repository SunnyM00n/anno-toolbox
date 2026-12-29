"""The native backend's parts of the game's island look: the shipped shaders' terrain, objects, water, ocean,
copies, rivers, shading, post and height pages, each made where it binds and said once where it does not.

``CGameNative`` is a base of ``desktopgame.CGameIsland``; it only builds what ``CGameIsland._make`` asks for.
"""

from __future__ import annotations

from typing import Any

from ...infra.i18n import tr
from .. import terrainnative, terrainpages


class CGameNative:
    """``CGameIsland``'s native backend set-up."""

    m_renderer: Any  # desktoprender.CRenderer
    m_source: Any  # render.shaderview.CShaderSource
    m_quality: Any  # render.quality.SQuality the frame was made for
    m_terrain: Any  # terraindraw.CTerrain
    m_extras: Any  # gameextras.CFrameExtras
    m_native: Any
    m_native_objects: Any
    m_native_water: Any
    m_native_shading: Any
    m_native_post: Any
    m_native_ocean: Any
    m_native_copies: Any
    m_native_inland: Any
    _m_device: Any  # the native module's device
    _m_handover: Any
    _m_natives: Any

    def _make_native(self, natives) -> None:
        """The native backend on QRhi's device where the shipped shaders read, and the terrain by them
        (``terrainnative``); else, or when its pipelines are refused, the current path draws it (said once)."""
        if natives is None:
            return
        from .. import nativecompute, nativegpu

        try:
            if isinstance(natives, Exception):
                raise natives
            device = nativegpu.attach(self.m_renderer.m_ctx.m_rhi)
            nativegpu.check(device)
        except Exception as exc:  # the whole native look off, said once and by View > Rendering's switch
            why = f"{type(exc).__name__}: {exc}"[:300]
            nativegpu.failed(why)
            self.m_renderer._message(tr("islands.shipped_shaders_off", reason=why))
            return
        try:
            self._m_device = device
            self._m_handover = nativecompute.CHandover(self._m_device, self.m_renderer.m_ctx.m_rhi)
            self._m_natives = natives
            if terrainnative.is_enabled():
                self.m_native = terrainnative.CNativeTerrain(self._m_device, natives, has_stencil=True)
                self.m_native.m_is_deferred = True  # submitted once a frame (``_submit_native``)
        except Exception as exc:
            self.m_native = None
            if self._m_handover is None:  # the set-up failed before the handover: nothing below gets a null one
                self._m_device = None
            self.m_renderer._message(tr("islands.games_native_terrain", reason=f"{type(exc).__name__}: {exc}"[:300]))
        from .. import objectsnative, waternative

        if self._m_device is not None and objectsnative.is_enabled():
            try:
                dropped = self.m_quality.dropped_levels if self.m_quality is not None else 0
                self.m_native_objects = objectsnative.CNativeObjects(self._m_device, natives, True, dropped)
                self.m_native_objects.m_is_deferred = True
            except Exception as exc:  # the objects by the current path, said once
                self.m_renderer._message(
                    tr("islands.games_native_objects", reason=f"{type(exc).__name__}: {exc}"[:300])
                )
        if self._m_device is not None and waternative.is_enabled():
            try:
                self.m_native_water = waternative.CNativeWater(self._m_device, natives)
            except Exception as exc:  # the water by the current path, said once
                self.m_renderer._message(tr("islands.games_native_water", reason=f"{type(exc).__name__}: {exc}"[:300]))
        self._make_ocean(natives)
        self._make_copies(natives)
        self._make_inland(natives)

    def _make_ocean(self, natives) -> None:
        """The ocean's simulation by the shipped shaders (``oceannative``), run by ``CFrameExtras``; else, or when
        it does not bind, the current path's (said once)."""
        from .. import gameocean, oceannative

        if self._m_device is None or self.m_extras is None or not oceannative.is_enabled():
            return
        try:
            water = gameocean.read_water(self.m_source.ambient_text())
            self.m_native_ocean = oceannative.CNativeOcean(self._m_device, natives, self._m_handover, water)
            self.m_extras.m_native_ocean = self.m_native_ocean
        except Exception as exc:
            why = f"{oceannative.STEM}: {type(exc).__name__}: {exc}"[:300]
            self.m_renderer._message(tr("islands.games_native_water", reason=why))

    def _make_copies(self, natives) -> None:
        """The water's depth copy by the shipped shader (``copiesnative``), run by ``gamewater.CSceneCopies``; else,
        or when it does not bind, the current path's (said once)."""
        from .. import copiesnative

        if self._m_device is None or self.m_extras is None or not copiesnative.is_enabled():
            return
        try:
            self.m_native_copies = self.m_extras.m_native_copies = copiesnative.CNativeCopies(self._m_device, natives)
        except Exception as exc:
            why = f"{copiesnative.STEM}: {type(exc).__name__}: {exc}"[:300]
            self.m_renderer._message(tr("islands.games_native_water", reason=why))

    def _make_inland(self, natives) -> None:
        """The rivers' compute passes by the shipped shaders (``inlandnative``), run by ``gameinland.CInlandWater``;
        else, or when they do not bind, the current path's (said once)."""
        from .. import inlandnative

        if self._m_device is None or not inlandnative.is_enabled():
            return
        try:
            self.m_native_inland = inlandnative.CNativeInland(self._m_device, natives)
        except Exception as exc:
            self.m_renderer._message(
                tr("islands.games_native_water", reason=f"rivers: {type(exc).__name__}: {exc}"[:300])
            )

    def _make_shading(self, tables) -> None:
        """The light, sky, haze, clouds and the cascades' fit by the shipped shaders (``shadingnative``) where the
        native backend runs; else, or when they do not bind, the current path's (said once)."""
        from .. import gamesky, shadingnative

        if self._m_device is None or not shadingnative.is_enabled():
            return
        try:
            atmosphere = gamesky.read_atmosphere(self.m_source.ambient_text())
            self.m_native_shading = shadingnative.CNativeShading(self._m_device, self._m_natives, self._m_handover,
                                                              self.m_renderer.m_ctx.m_rhi, tables, atmosphere)  # fmt: skip
        except Exception as exc:
            self.m_renderer._message(tr("islands.games_native_shading", reason=f"{type(exc).__name__}: {exc}"[:300]))

    def _make_post(self) -> None:
        """The eye adaptation, grade, tone map and composite by the shipped shaders (``postnative``) where the
        native backend runs; else, or when they do not bind, the current path's (said once)."""
        from .. import postnative

        if self._m_device is None or not postnative.is_enabled():
            return
        try:
            self.m_native_post = postnative.CNativePost(self._m_device, self._m_natives)
        except Exception as exc:
            self.m_renderer._message(tr("islands.games_native_post", reason=f"{type(exc).__name__}: {exc}"[:300]))

    def _new_pages(self, stages, is_native: bool = True):
        """The height pages by the shipped shaders on the native backend where they read (``pagesnative``), else by
        the current path's compile (``stages``; its error said); None without either."""
        from .. import pagesnative

        session, ctx = self.m_renderer.m_session, self.m_renderer.m_ctx
        if is_native and self._m_handover is not None and pagesnative.is_enabled():
            try:
                return pagesnative.CNativePages(self._m_device, self._m_natives, self._m_handover, float(session.m_size_tiles),
                                               self.m_terrain.m_island)  # fmt: skip
            except Exception as exc:
                self.m_renderer._message(tr("islands.games_native_pages", reason=f"{type(exc).__name__}: {exc}"[:300]))
        if isinstance(stages, Exception):
            self.m_renderer._message(
                tr("islands.games_height_pages", reason=f"{type(stages).__name__}: {stages}"[:300])
            )
        return (
            terrainpages.CPages(ctx.m_rhi, stages, float(session.m_size_tiles), self.m_terrain.m_island)
            if isinstance(stages, dict)
            else None
        )
