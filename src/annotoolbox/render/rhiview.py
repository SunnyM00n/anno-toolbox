"""The backend setting and the QRhi view: which device a 3D view draws with, and a ``QRhiWidget`` that hands each
frame to a renderer through ``rhidevice.CRhiContext``.

``chosen(setting)`` is the backend in use (``ANNO_RENDERER`` over the setting over Direct3D 12 where there is one,
else ``DEFAULT``: ``gl`` on Linux, QRhi's OpenGL under Wayland); ``gl`` is the OpenGL device (moderngl, the views'
own ``QOpenGLWidget``), the others are QRhi's. ``CRhiView`` is the widget: a subclass draws in ``draw(ctx, screen,
size)``; ``picture()`` draws a frame unshown. docs/tool-suite.md section 21; docs/apps/viewer.md; docs/linux.md.
"""

from __future__ import annotations

import functools
import os
import sys
import traceback

import shiboken6
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QGuiApplication, QOpenGLContext, QRhi, QRhiGles2InitParams, QSurfaceFormat
from PySide6.QtWidgets import QRhiWidget

from ..infra.i18n import tr
from . import vulkanprobe
from .nativelook import direct3d_here
from .rhidevice import CRhiContext
from .shaderbake import TARGETS

ENV = "ANNO_RENDERER"
DEBUG_ENV = "ANNO_D3D12_DEBUG"  # "1": the graphics API's debug layer, where Windows' Graphics Tools are installed
BACKENDS = ("gl", "d3d12", "d3d11", "vulkan", "opengl")  # gl: moderngl; opengl: QRhi's OpenGL backend
DEFAULT = "gl"
LABELS = {"gl": "OpenGL (moderngl)", "d3d12": "Direct3D 12", "d3d11": "Direct3D 11", "vulkan": "Vulkan",
          "opengl": "OpenGL (Qt's QRhi)"}  # fmt: skip  # i18n: ok (the APIs' own names)
EGL_PLATFORMS = ("wayland", "eglfs", "minimalegl")  # Qt platforms whose OpenGL contexts are EGL
_API = {
    "d3d12": QRhiWidget.Api.Direct3D12,
    "d3d11": QRhiWidget.Api.Direct3D11,
    "vulkan": QRhiWidget.Api.Vulkan,
    "opengl": QRhiWidget.Api.OpenGL,
}


def chosen(setting: str = "") -> str:
    """The backend a view uses: ``ANNO_RENDERER``, else the setting, else Direct3D 12 where the machine can make a
    device of it (117's islands open in the game's look there: island-117-view.md "Speed", part 7), else
    ``DEFAULT``; an unknown name counts as none, and so does one this system cannot draw with (a Direct3D name kept
    by a settings file from Windows, a Vulkan the probe does not find)."""
    for name in (os.environ.get(ENV, ""), setting):
        if name.lower() in BACKENDS and _usable(name.lower()):
            return name.lower()
    return "d3d12" if _has_d3d12() else _default()


def offered(has_opengl: bool = True) -> list[str]:
    """The backends this machine can draw with (``gl`` unless Qt's contexts are EGL; the others when a device of
    them can be made), in ``BACKENDS`` order; the settings and the Viewer's Rendering menu list these.
    ``has_opengl`` False leaves QRhi's OpenGL out: its probe makes a context on the window's thread."""
    found = [] if blocked("gl") else ["gl"]
    return found + [name for name in BACKENDS[1:] if (has_opengl or name != "opengl") and _probed(name)]


@functools.cache
def _probed(name: str) -> bool:
    """``available(name)`` once a process (a device probe takes 0.25 to 0.7 s and the machine's answer holds while the
    process runs; ``reset_probes`` for a test). The cache holds no lock, so the window's thread
    never waits for a worker that probes the same backend: both probe, and the later answer is the same."""
    try:
        return available(name)
    except Exception:  # pattern: ok (a boundary: a backend that cannot even be probed is not there)
        return False


def warm_probes() -> None:
    """Probe Direct3D 12 and 11 and Vulkan now, from a thread that is not the window's (viewer-performance.md "Built:
    the open's probes"). QRhi's OpenGL is not probed here: its context is made on the window's thread."""
    for name in BACKENDS[1:]:
        if name != "opengl":
            _probed(name)


def reset_probes() -> None:
    """Forget the probed backends (a test, or a machine whose devices changed under a long-lived process)."""
    _probed.cache_clear()


def _default() -> str:
    """``DEFAULT``; under Wayland QRhi's OpenGL, since moderngl cannot attach to its EGL contexts."""
    if not _moderngl_attaches() and _opengl_fits():
        return "opengl"
    return DEFAULT


def _moderngl_attaches() -> bool:
    """False where Qt's OpenGL contexts are EGL (Wayland): moderngl's detector looks for GLX ones and failed there."""
    return not (sys.platform.startswith("linux") and QGuiApplication.platformName().startswith(EGL_PLATFORMS))


def _opengl_fits() -> bool:
    return _probed("opengl")


def _usable(name: str) -> bool:
    if name in ("d3d12", "d3d11"):
        return direct3d_here()
    if name == "gl":
        return _moderngl_attaches()
    if name == "vulkan" and not direct3d_here():
        return vulkanprobe.probe().is_ok
    return True


def blocked(name: str) -> str:
    """Why a backend is not offered here, in the interface language ("" when it can be)."""
    if name in ("d3d12", "d3d11") and not direct3d_here():
        return tr("common.backend_windows_only")
    if name == "vulkan" and not (probe := vulkanprobe.probe()).is_ok:
        return probe.why
    if name == "gl" and not _moderngl_attaches():
        return tr("common.backend_gl_not_wayland")
    return ""


def _has_d3d12() -> bool:
    """Whether a Direct3D 12 device can be made (probed once a process)."""
    return _probed("d3d12")


def is_rhi(name: str) -> bool:
    return name in _API


def api_of(name: str) -> str:
    """The API a backend composes its window with: a window keeps the first it shows (``gl`` and ``opengl`` share
    OpenGL), so a view can switch only between backends of one API while its window is open."""
    return "opengl" if name in ("gl", "opengl") else name


def composable(name: str, is_gl_host: bool) -> str:
    """The backend a view can use in its window: one that also holds OpenGL views (the island editor's) composes
    only OpenGL, so Direct3D and Vulkan become QRhi's OpenGL backend there."""
    return "opengl" if is_gl_host and name in ("d3d12", "d3d11", "vulkan") else name


def available(name: str) -> bool:
    """Whether this machine can draw with the backend (a device of it can be made, for OpenGL one that runs our
    shaders); ``gl`` is not probed here."""
    if name in ("d3d12", "d3d11") and sys.platform == "win32":
        from PySide6.QtGui import QRhiD3D11InitParams, QRhiD3D12InitParams  # Qt's Windows builds only

        if name == "d3d12":
            return QRhi.probe(QRhi.Implementation.D3D12, QRhiD3D12InitParams())
        return QRhi.probe(QRhi.Implementation.D3D11, QRhiD3D11InitParams())
    if name == "opengl":
        params = QRhiGles2InitParams()
        params.fallbackSurface = QRhiGles2InitParams.newFallbackSurface()
        return QRhi.probe(QRhi.Implementation.OpenGLES2, params) and _opengl_runs_our_glsl()
    if name == "vulkan":
        return vulkanprobe.probe().is_ok
    return False


def _opengl_runs_our_glsl() -> bool:
    """Whether QRhi's OpenGL context is desktop OpenGL of the GLSL version ``shaderbake`` bakes: an older driver
    (Qt's software OpenGL is 3.0) makes the device but refuses every pipeline of ours."""
    version = int(TARGETS[TARGETS.index("--glsl") + 1])
    ctx = QOpenGLContext()
    ctx.setFormat(QSurfaceFormat.defaultFormat())  # what the backend asks for
    if not ctx.create():
        return False
    fmt = ctx.format()
    return not ctx.isOpenGLES() and (fmt.majorVersion(), fmt.minorVersion()) >= divmod(version // 10, 10)


class CRhiView(QRhiWidget):
    """A 3D view on a QRhi backend; ``draw`` is the subclass's frame, ``failed`` the first error a frame raised."""

    def __init__(self, backend: str = "d3d12", parent=None) -> None:
        super().__init__(parent)
        self.m_backend = backend
        self.setApi(_API[backend])
        if os.environ.get(DEBUG_ENV, "") == "1":  # the native backend's checks (native-backend.md 8.2)
            self.setDebugLayerEnabled(True)
        self.m_ctx: CRhiContext | None = None
        self.m_failed = ""
        self._m_device = None

    def initialize(self, command_buffer) -> None:
        device = shiboken6.getCppPointer(self.rhi())[0]
        if self.m_ctx is None or device != self._m_device:
            self.m_ctx, self._m_device = CRhiContext(self.rhi()), device
            self.ready(self.m_ctx)

    def ready(self, ctx: CRhiContext) -> None:
        """The device is made (again, after the widget moved to another window): the subclass makes its renderer."""

    def releaseResources(self) -> None:  # QRhiWidget's: its QRhi goes away, every resource of it is destroyed now
        ctx, self.m_ctx, self._m_device = self.m_ctx, None, None
        if ctx is None:
            return
        try:
            self.released(ctx)
        except Exception as exc:  # pattern: ok (a boundary: an error inside Qt's call would vanish; kept in ``failed``)
            self.m_failed = self.m_failed or f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        finally:
            if getattr(ctx, "m_rhi", None) is not None:  # the native backend's hold on the device (it would keep the
                from . import nativegpu  # device alive) goes first; imported here: it is Windows only

                nativegpu.detach(ctx.m_rhi)
            ctx.release()

    def released(self, ctx: CRhiContext) -> None:
        """The device goes away (the widget moved to another window, its window closes; ``ready`` follows when it
        draws again): the subclass releases its renderer here, whose resources are this device's."""

    def render(self, command_buffer) -> None:
        if self.m_ctx is None:
            return
        screen = self.m_ctx.begin(command_buffer, self.colorTexture())
        size = self.colorTexture().pixelSize()
        for step in (lambda: self.draw(self.m_ctx, screen, (size.width(), size.height())), self.m_ctx.end):
            try:
                step()
            except (
                Exception
            ) as exc:  # pattern: ok (a boundary: an error inside Qt's call would vanish; kept for the view)
                if not self.m_failed:
                    self.m_failed = f"{type(exc).__name__}: {exc}"
                    traceback.print_exc()

    def draw(self, ctx: CRhiContext, screen, size_px: tuple[int, int]) -> None:
        """One frame into ``screen`` (``size_px``)."""

    def picture(self, width_px: int, height_px: int):
        """One frame at ``width_px`` x ``height_px`` as a ``QImage``: a standalone view is drawn off screen; a view hidden
        inside a window (another app's page in front) gives None and keeps its place and size."""
        if not self.isVisible():
            if self.parentWidget() is not None:
                return None
            self.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)  # never shown: one device for every grab
            self.resize(width_px, height_px)
            self.show()
        self.setFixedColorBufferSize(width_px, height_px)
        try:
            return self.grabFramebuffer()
        finally:
            self.setFixedColorBufferSize(QSize())  # the widget's own size again for the frames on screen
