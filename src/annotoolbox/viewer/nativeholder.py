"""The device side of the viewer's native path: what ``gamepass.CGamePass`` holds once 117's look is drawn through the
module (the native device on the view's own QRhi device, the handover of textures, the install's shipped shaders), and
the viewer's own failure flag.

``CNativeHolder(pass_)`` is the entry; ``ready()`` once a frame says whether the native parts can draw (False while the
shaders read, or for good once ``m_failed`` says why). A failure here turns this viewer's native path off, said once; it
never calls ``nativegpu.failed``, which would turn off the island editor's too. ``is_possible`` says whether a viewer
may try at all. docs/viewer.md "The renderer".
"""

from __future__ import annotations

from ..infra.i18n import tr
from ..render import nativecompute, nativegpu, nativeparts

JOB = "native-shaders"  # the loader job that makes the install's ``CNativeShaders``
BACKEND = "D3D12"  # the QRhi backend's name the module attaches to


def is_possible(rhi) -> str:
    """Why the native path cannot be tried on this QRhi ("" when it can): the switch is read by the caller. Not the
    app-wide ``nativegpu.failed``: another view's device that refused the module says nothing of this one."""
    if not nativegpu.available():
        return nativegpu.reason()
    if not nativegpu.wanted():
        return "the game's shipped shaders are switched off"
    if rhi is None or rhi.backendName() != BACKEND:
        return "the view does not draw on Direct3D 12"
    return ""


class CNativeHolder:
    """The native path's device side of one ``CGamePass``: made on the first frame where the switch is on and the
    install's source is read; released with the pass's frame."""

    def __init__(self, owner) -> None:
        self.m_owner = owner
        self.m_device = None  # nativegpu.attach: NVRHI over the view's QRhi device
        self.m_handover = None  # nativecompute.CHandover: QRhi textures given to the module and taken back
        self.m_natives = None  # shadernative.CNativeShaders, shared by the session (``nativeparts.shared``)
        self.m_failed = ""  # why this viewer's native path is off ("" while it may be tried)
        self.m_objects = None  # objectsnative.CNativeObjects, made by ``m_model`` with its first group
        self.m_model = None  # nativemodel.CNativeModel: the groups the module draws (owns ``m_objects``)
        self.m_shading = None  # shadingnative.CNativeShading and the post

    def ready(self) -> bool:
        """The device, its handover and the shaders are in: the native parts may draw this frame."""
        if self.m_failed:
            return False
        try:
            if self.m_device is None and not self._attach():
                return False
            return self._shaders()
        except Exception as exc:  # the viewer's look draws by QRhi from now on
            self.fail(f"{type(exc).__name__}: {exc}"[:300])
            return False

    def fail(self, why: str) -> None:
        """This viewer's native path off for good, said once (``renderer.say``)."""
        if self.m_failed:
            return
        self.m_failed = why
        self.m_owner.m_renderer.say(tr("viewer.native_viewer_off", reason=why))

    def _attach(self) -> bool:
        rhi = self.m_owner.m_renderer.m_ctx.m_rhi
        why = is_possible(rhi)
        if why:
            self.fail(why)
            return False
        device = nativegpu.attach(rhi)
        nativegpu.check(device)
        self.m_device = device
        self.m_handover = nativecompute.CHandover(device, rhi)
        return True

    def _shaders(self) -> bool:
        if self.m_natives is not None:
            return True
        owner = self.m_owner
        source = owner._ready()
        if source is None:
            return False
        tree = owner.m_renderer.m_files.m_files
        got = owner.m_sources.get(JOB, lambda: nativeparts.shared(tree, source.m_compiler, source=source))
        if isinstance(got, Exception):
            raise got
        self.m_natives = got
        return got is not None

    def release(self) -> None:
        """The handover and what the native parts made let go (the device stays attached to the view's QRhi)."""
        for name in ("m_shading", "m_model", "m_objects", "m_handover"):  # the model before ``m_objects``: it frees it
            held = getattr(self, name)
            if held is not None and hasattr(held, "release"):
                held.release()
        self.m_shading = self.m_model = self.m_objects = self.m_handover = self.m_device = None
