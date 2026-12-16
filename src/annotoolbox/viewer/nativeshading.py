"""The viewer's frame parts through the module: 117's deferred shading, sky, clouds, haze and cascades' fit
(``render.shadingnative``) and its post chain (``render.postnative``), made as the island view makes them, over the
viewer's QRhi frame; the GPU culling of the native casters once the native fit runs.

``CNativeLook(owner, holder)`` is the entry (``holder.m_shading``): ``shading`` makes its part once (None where it
fails: said once, QRhi's alone then), ``post_into`` runs the post into the view's target, ``take_failures`` turns off a
part that failed while recording, ``pin`` fixes the accumulation and eye for a bench. The terrain inputs a viewer has no
session for (fog map, height maps) are the module's stand-ins. docs/viewer.md "The renderer".
"""

from __future__ import annotations

import time

from ..infra.i18n import tr
from ..render import atmospherenative, gamesky, nativegpu, postnative, shadingnative
from ..render.nativeforeign import CNativeError

SHADING, POST = "shading", "post"
CULL = "culling"


class CNativeLook:
    """The shading and the post of one viewer pass on the native device (module docstring)."""

    def __init__(self, owner, holder) -> None:
        self.m_owner, self.m_holder = owner, holder
        self.m_shading: shadingnative.CNativeShading | None = None
        self.m_post: postnative.CNativePost | None = None
        self.m_failed: dict[str, str] = {}  # part -> why it is the QRhi path's from now on
        self._m_is_culling = None  # whether the objects' casters are culled on the GPU (None: not tried yet)

    def _say(self, key: str, part: str, why: str) -> None:
        self.m_failed[part] = why
        self.m_owner.m_renderer.say(tr(key, reason=why[:300]))

    def shading(self, tables, atmosphere_text: str):
        """The native shading of this device (None: it failed, or the switch ``ANNO_NATIVE_SHADING`` is 0)."""
        if self.m_shading is not None or SHADING in self.m_failed or not shadingnative.is_enabled():
            return self.m_shading
        holder = self.m_holder
        try:
            self.m_shading = shadingnative.CNativeShading(
                holder.m_device, holder.m_natives, holder.m_handover, self.m_owner.m_renderer.m_ctx.m_rhi, tables,
                gamesky.read_atmosphere(atmosphere_text))  # fmt: skip
        except Exception as exc:  # pattern: ok (a boundary: the shipped shaders do not bind; QRhi's shading then)
            self._say("islands.games_native_shading", SHADING, f"{type(exc).__name__}: {exc}")
        return self.m_shading

    def _post(self):
        if self.m_post is not None or POST in self.m_failed or not postnative.is_enabled():
            return self.m_post
        try:
            self.m_post = postnative.CNativePost(self.m_holder.m_device, self.m_holder.m_natives)
        except Exception as exc:  # pattern: ok (a boundary: the shipped shaders do not bind; QRhi's post then)
            self._say("islands.games_native_post", POST, f"{type(exc).__name__}: {exc}")
        return self.m_post

    def post_into(self, ctx, source, size_px: tuple[int, int], lut, framebuffer, noise=None) -> bool:
        """The eye adaptation, grade, tone map and composite into ``framebuffer`` by the shipped shaders; False where
        they do not draw (the QRhi path's then: no native shading to give the noise, a failed part, a target the
        module has no format for)."""
        post = self._post()
        if post is None or post.m_error:
            return False
        tables = self.m_shading.m_tables if self.m_shading is not None else {}
        noise = tables.get("cBlueNoiseTex") or noise
        try:
            post.run(ctx, source, size_px, framebuffer, size_px, postnative.SMaps(lut, noise))
        except CNativeError as exc:  # a view target the module has no format for: said once
            post.m_error = str(exc)
            return False
        return True

    def cull(self, objects, options_wanted: bool = True) -> bool:
        """Whether the native objects' casters are culled on the GPU by the native fit's cascades (the island view's
        ``_cull_on_gpu``): the culling's shaders made once for ``objects`` (``objectsnative.CNativeObjects``), a failure
        said once and the CPU's culling after it."""
        fit_runs = self.m_shading is not None and not self.m_shading.m_error
        if objects is None or objects.m_error or not fit_runs or CULL in self.m_failed:
            return False
        from ..render import shadowcullnative

        cull = objects.m_cull
        if cull is not None and (cull.m_error or not options_wanted):
            if cull.m_error:
                self._say("islands.games_native_objects", CULL, f"culling: {cull.m_error}")
            cull.release()
            objects.m_cull = cull = None
        if options_wanted and cull is None and CULL not in self.m_failed:
            try:
                holder = self.m_holder
                objects.m_cull = shadowcullnative.CShadowCull(holder.m_device, holder.m_natives)
            except Exception as exc:  # pattern: ok (a boundary: the shaders do not bind; the CPU culls, said once)
                self._say("islands.games_native_objects", CULL, f"culling: {exc}")
        return objects.m_cull is not None

    def take_failures(self) -> None:
        """A part that raised while the last frame was recorded is the QRhi path's from now on, said once."""
        for part, key, attribute in ((SHADING, "islands.games_native_shading", "m_shading"),
                                     (POST, "islands.games_native_post", "m_post")):  # fmt: skip
            held = getattr(self, attribute)
            if held is not None and held.m_error:
                self._say(key, part, held.m_error)
                held.release()
                setattr(self, attribute, None)

    def settling(self) -> bool:
        """The clouds and fog still fill in over frames, or the sky's chain still runs: the view draws on."""
        return self.m_shading is not None and not self.m_shading.m_error and self.m_shading.settling()

    def restart(self) -> None:
        """A new model: the eye adaptation starts at its target at once."""
        if self.m_post is not None:
            self.m_post.restart()

    def pin(self, step: float) -> None:
        """For a bench (``out/viewer-perf/pin.py``): the clouds' and fog's accumulation and history made anew, the
        eye adaptation at its target and on fixed steps of ``step`` seconds from the next frame."""
        shading = self.m_shading
        if shading is not None:
            part = shading.m_atmosphere_part
            part.m_history.release()
            part.m_history = atmospherenative.CScatteringHistory(shading)
        if self.m_post is not None:
            self.m_post.steady(step)
            self.m_post.restart()

    def end_frame(self) -> None:
        """The frame done: the parts' wrapped QRhi resources counted, the device's frame ended once for every native
        part of the viewer (the pipelines this start made are kept for the next)."""
        for part in (self.m_shading, self.m_post):
            if part is not None:
                part.end_frame()
        device = self.m_holder.m_device
        if device is not None:
            device.end_frame()
            nativegpu.keep_pipelines(device, time.monotonic())

    def release(self) -> None:
        for part in (self.m_post, self.m_shading):
            if part is not None:
                part.release()
        self.m_shading = self.m_post = None
