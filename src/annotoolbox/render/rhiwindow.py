"""The 3D view in a native window of its own: a ``QWindow`` with its own QRhi (Direct3D 12) and swap chain inside a
widget, so the window's thread records the next frame while the GPU draws the last one. A ``QRhiWidget`` waits for
each frame's GPU work before its paint event ends (docs/rendering/performance.md section 6.7).

``CRhiWindowView`` is the widget, with ``rhiview.CRhiView``'s interface (``ready``, ``released``, ``draw``, ``picture``,
``grabFramebuffer``, ``rhi``); ``is_possible(backend)`` says where one can be made. ``CRhiSurface`` is the window, and
``CChildMirror`` draws the widget's children over the frame, since the native window covers them.
"""

from __future__ import annotations

import math
import os
import statistics
import struct
import sys
import time
import traceback
from collections import deque

from PySide6.QtCore import QEvent, QPoint, QPointF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QGuiApplication,
    QImage,
    QPainter,
    QPlatformSurfaceEvent,
    QRegion,
    QRhi,
    QRhiSwapChain,
    QRhiTexture,
    QSurface,
    QWindow,
)
from PySide6.QtWidgets import QWidget

from . import rhipass
from .nativepass import CComposite
from .rhidevice import CFramebuffer, CRhiContext, CTexture
from .rhiview import DEBUG_ENV, CRhiView

OWN_WINDOW = "own_window"  # the key of the settings switch in ``Settings.view_switches``
VSYNC_OFF = "vsync_off"  # settings-only switches for a bench: VSync off, and the frame cap (``FRAME_CAP_FPS``)
FRAME_CAP = "frame_cap"
GPU_BOUND_MS = 0.5  # the game calls a frame GPU-bound when its wait for the last frame's fence is this long or longer
FRAME_CAP_FPS = 60  # the optional frame cap (``set_pacing``) [I]
CAP_WEIGHTS = (0.5, 0.25, 0.125, 0.125)  # the game's weights of the last four frames' work times, newest first
RECENT_FRAMES = 30  # the frames the GPU-bound share and the median wait are taken over
MIRRORED = 4  # child widgets drawn over the frame at most: the view has three (frame rate, cursor's tile, hint) [O]
PRESENT_FS = """
#version 330
uniform sampler2D frame; uniform sampler2D children;
uniform vec4 places[4]; uniform vec4 sources[4]; uniform int childCount;
in vec2 vNdc; out vec4 color;  // read below: Direct3D 12 refuses a pixel shader whose inputs skip the vertex's first
void main() {
    if (abs(vNdc.x) > 2.0) discard;
    vec2 at = gl_FragCoord.xy;
    vec3 rgb = texelFetch(frame, ivec2(at), 0).rgb;
    for (int i = 0; i < childCount; i++) {
        vec2 inside = at - places[i].xy;
        if (all(greaterThanEqual(inside, vec2(0.0))) && all(lessThan(inside, places[i].zw))) {
            vec4 child = texelFetch(children, ivec2(sources[i].xy + inside), 0);  // premultiplied
            rgb = child.rgb + rgb * (1.0 - child.a);
        }
    }
    color = vec4(rgb, 1.0);
}
"""


def is_switched_on(settings) -> bool:
    """Whether the view draws in a window of its own (``OWN_WINDOW`` of ``view_switches``; on unless turned off, since
    2026-12-16; the island view and the viewer's 3D view read the one switch)."""
    return bool(getattr(settings, "view_switches", {}).get(OWN_WINDOW, True))


def pacing_of(settings) -> tuple[bool, float]:
    """The settings' VSync-off switch and frame cap in frames a second (0: none), as ``set_pacing`` takes them."""
    stored = getattr(settings, "view_switches", {})
    return bool(stored.get(VSYNC_OFF, False)), FRAME_CAP_FPS if stored.get(FRAME_CAP) else 0.0


def is_possible(backend: str) -> bool:
    """Whether the view can draw in a window of its own here: Direct3D 12 on Windows' own platform (Qt's offscreen
    platform, the tests', makes no native windows)."""
    platform = QGuiApplication.platformName() if QGuiApplication.instance() is not None else ""
    return backend == "d3d12" and sys.platform == "win32" and platform == "windows"


def stack(sizes_px: list[tuple[int, int]]) -> tuple[tuple[int, int], list[int]]:
    """One image holding pictures of ``sizes_px`` one under the other: its size and each picture's top row."""
    tops, height_px = [], 0
    for _width_px, picture_height_px in sizes_px:
        tops.append(height_px)
        height_px += picture_height_px
    return (max((width_px for width_px, _ in sizes_px), default=1) or 1, height_px or 1), tops


def scale_rect(rect: tuple[int, int, int, int], ratio: float) -> tuple[int, int, int, int]:
    """A widget's rectangle (x, y, width, height in its parent) in the frame's pixels."""
    x, y, width, height = rect
    left, top = round(x * ratio), round(y * ratio)
    return left, top, max(1, round((x + width) * ratio) - left), max(1, round((y + height) * ratio) - top)


def pack_rects(rects: list[tuple[int, int, int, int]], count: int) -> bytes:
    """``count`` rectangles as a std140 ``vec4`` array, zeros past the given ones."""
    padded = [*rects, *[(0, 0, 0, 0)] * count][:count]
    return b"".join(struct.pack("4f", *(float(value) for value in rect)) for rect in padded)


class CChildMirror:
    """The view's visible child widgets but ``skipped`` drawn into one image, one under the other, again only when one
    of them changed; ``places`` and ``sources`` say where each stands in the frame and in the image."""

    def __init__(self, view: QWidget, skipped: QWidget) -> None:
        self.m_view, self.m_skipped = view, skipped
        self.m_key: tuple | None = None
        self.m_image: QImage | None = None  # premultiplied RGBA in the frame's pixels
        self.m_places: list[tuple[int, int, int, int]] = []
        self.m_sources: list[tuple[int, int, int, int]] = []
        self.m_texture: CTexture | None = None  # the image on the device
        self.m_uploaded: tuple | None = None  # the key of what the texture holds

    def collect_children(self) -> list[QWidget]:
        """The visible child widgets drawn in the view; a child window (the view's context menu) is a window of its
        own over the native one, and its place is on the screen, not in the view."""
        found = self.m_view.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly)
        shown = [child for child in found if child is not self.m_skipped and child.isVisible()]
        return [child for child in shown if not child.isWindow()][:MIRRORED]

    def refresh(self, ratio: float) -> bool:
        """The image made again when a child's place, size or text changed; True when it was."""
        children = self.collect_children()
        key = (ratio, *((child.geometry().getRect(), getattr(child, "text", str)()) for child in children))
        if key == self.m_key:
            return False
        self.m_key = key
        rects = [child.geometry() for child in children]
        self.m_places = [scale_rect((rect.x(), rect.y(), rect.width(), rect.height()), ratio) for rect in rects]
        (width_px, height_px), tops = stack([(place[2], place[3]) for place in self.m_places])
        self.m_sources = [(0, top, place[2], place[3]) for top, place in zip(tops, self.m_places, strict=True)]
        image = QImage(width_px, height_px, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        for child, top in zip(children, tops, strict=True):
            painter.resetTransform()
            painter.translate(QPointF(0.0, float(top)))
            painter.scale(ratio, ratio)
            child.render(painter, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
        painter.end()
        self.m_image = image.convertToFormat(QImage.Format.Format_RGBA8888_Premultiplied)
        return True

    def texture(self, ctx) -> CTexture:
        """The image on ``ctx``'s device, uploaded again when it changed (one clear pixel before the first)."""
        image = self.m_image
        if image is None:
            image = QImage(1, 1, QImage.Format.Format_RGBA8888_Premultiplied)
            image.fill(Qt.GlobalColor.transparent)
        size_px = (image.width(), image.height())
        data = bytes(image.constBits())[: size_px[0] * size_px[1] * 4]
        texture = self.m_texture
        if texture is not None and texture.size != size_px:
            texture.release()
            texture = None
        if texture is None:
            texture = ctx.texture(size_px, 4, data)
        elif self.m_uploaded != self.m_key:
            texture.write(data)
        self.m_texture, self.m_uploaded = texture, self.m_key
        return texture

    def release(self) -> None:
        if self.m_texture is not None:
            self.m_texture.release()
        self.m_texture, self.m_uploaded = None, None


class CFramePacing:
    """What paces the window's frames (performance.md section 6.7): the wait in ``beginFrame`` of each frame, which the
    game's threshold turns into a GPU-bound flag, and the optional cap's wait after a frame (the game's weighted work
    time of the last four frames)."""

    def __init__(self) -> None:
        self.m_waits_ms: deque[float] = deque(maxlen=RECENT_FRAMES)
        self.m_works_s: deque[float] = deque(maxlen=len(CAP_WEIGHTS))  # newest first
        self.m_next_at_s = 0.0  # the moment the cap lets the next frame start

    @staticmethod
    def is_gpu_bound_wait(wait_ms: float) -> bool:
        """Whether a frame that waited ``wait_ms`` in ``beginFrame`` was limited by the graphics card."""
        return wait_ms >= GPU_BOUND_MS

    def note_wait(self, wait_ms: float) -> None:
        self.m_waits_ms.append(wait_ms)

    def median_wait_ms(self) -> float:
        return statistics.median(self.m_waits_ms) if self.m_waits_ms else 0.0

    def gpu_bound_share(self) -> float:
        """The share of the recent frames that were GPU-bound (0 before the first frame)."""
        if not self.m_waits_ms:
            return 0.0
        return sum(self.is_gpu_bound_wait(wait_ms) for wait_ms in self.m_waits_ms) / len(self.m_waits_ms)

    def is_gpu_bound(self) -> bool:
        """Whether most of the recent frames were GPU-bound."""
        return self.gpu_bound_share() > 0.5

    def report(self) -> dict:
        """The recent frames' pacing for a bench's output."""
        return {
            "frames": len(self.m_waits_ms),
            "median_begin_frame_ms": round(self.median_wait_ms(), 3),
            "gpu_bound_share": round(self.gpu_bound_share(), 3),
            "is_gpu_bound": self.is_gpu_bound(),
        }

    def smoothed_work_s(self) -> float:
        """The last frames' work times weighted ½, ¼, ⅛, ⅛ (newest first; fewer frames share the weights left)."""
        weights = CAP_WEIGHTS[: len(self.m_works_s)]
        return sum(work * weight for work, weight in zip(self.m_works_s, weights, strict=False)) / (sum(weights) or 1.0)

    def note_work(self, work_s: float, end_s: float, cap_fps: float) -> None:
        """A frame's work took ``work_s`` and ended at ``end_s``: the next frame starts when the smoothed work time
        falls short of the cap's frame time by what is left (at once, with no cap)."""
        self.m_works_s.appendleft(work_s)
        if cap_fps <= 0:
            self.m_next_at_s = 0.0
            return
        self.m_next_at_s = end_s + max(0.0, 1.0 / cap_fps - self.smoothed_work_s())

    def delay_ms(self, now_s: float) -> int:
        """Whole milliseconds until the cap lets the next frame start (0: now)."""
        return max(0, math.ceil((self.m_next_at_s - now_s) * 1000.0))


class _CSwapChainTarget:
    """The swap chain's back buffer standing as a framebuffer's colour attachment: its size; never sampled."""

    samples = 0
    native = None

    def __init__(self, size_px: tuple[int, int]) -> None:
        self.size = size_px


class CRhiSurface(QWindow):
    """The native window the view draws into: a Direct3D surface that lets every input through to the widget beneath,
    so focus, shortcuts, drops and menus stay the widget's."""

    def __init__(self, view: CRhiWindowView) -> None:
        super().__init__()
        self.m_view = view
        self.setSurfaceType(QSurface.SurfaceType.Direct3DSurface)
        self.setFlag(Qt.WindowType.WindowTransparentForInput, True)
        self.setFlag(Qt.WindowType.WindowDoesNotAcceptFocus, True)

    def exposeEvent(self, event) -> None:  # Qt's name
        if self.isExposed():
            self.requestUpdate()

    def resizeEvent(self, event) -> None:  # Qt's name
        super().resizeEvent(event)
        self.requestUpdate()

    def event(self, event) -> bool:  # Qt's name
        kind = event.type()
        if kind == QEvent.Type.UpdateRequest:
            self.m_view.frame_now()
            return True
        if (
            kind == QEvent.Type.PlatformSurface
            and event.surfaceEventType() == QPlatformSurfaceEvent.SurfaceEventType.SurfaceAboutToBeDestroyed
        ):
            self.m_view.drop_swap_chain()  # it names this window; the device and the renderer stay
        return super().event(event)


class _CFallbackWidget(CRhiView):
    """The view as a ``QRhiWidget`` inside a window view whose own window could not start: its frames, device and
    errors are the window view's (``CRhiWindowView._fall_back``)."""

    def __init__(self, owner: CRhiWindowView) -> None:
        super().__init__(owner.m_backend, owner)
        self.m_owner = owner

    def ready(self, ctx: CRhiContext) -> None:
        self.m_owner.m_ctx = ctx
        self.m_owner.ready(ctx)

    def released(self, ctx: CRhiContext) -> None:
        self.m_owner.released(ctx)
        self.m_owner.m_ctx = None

    def draw(self, ctx: CRhiContext, screen, size_px: tuple[int, int]) -> None:
        self.m_owner.draw(ctx, screen, size_px)

    def render(self, command_buffer) -> None:
        super().render(command_buffer)
        if self.m_failed and not self.m_owner.m_failed:
            self.m_owner.m_failed = self.m_failed


class CRhiWindowView(QWidget):
    """A 3D view drawn into a window of its own (module docstring); ``draw`` is the subclass's frame, ``failed`` the
    first error a frame raised. A device or swap chain that cannot start (a remote desktop, a driver, a hybrid
    graphics card) before the first frame is presented makes the view a ``QRhiWidget`` instead, said by ``fellBack``."""

    fellBack = Signal(str)  # the own window did not start: why; the view draws as a widget from here on

    def __init__(self, backend: str = "d3d12", parent=None) -> None:
        super().__init__(parent)
        self.m_backend = backend
        self.m_widget: _CFallbackWidget | None = None  # the QRhiWidget that took over (``_fall_back``)
        self._m_has_presented = False  # a frame reached the swap chain: past it a failure is not a start failure
        self._m_is_falling_back = False
        self.m_ctx: CRhiContext | None = None
        self.m_failed = ""
        self._m_rhi: QRhi | None = None
        self._m_swap_chain: QRhiSwapChain | None = None
        self._m_render_pass = None
        self._m_texture = None  # the frame's colour (a QRhiTexture) at the swap chain's size
        self._m_frame: CTexture | None = None  # the same for the present pass
        self._m_grab = None  # a picture's colour at the size asked for
        self._m_present: CComposite | None = None
        self._m_display: CFramebuffer | None = None  # the swap chain's back buffer
        self._m_is_due = False  # a frame is asked for (``update``)
        self.m_pacing = CFramePacing()
        self.m_cap_fps = 0.0  # 0: no cap (``set_pacing``)
        self._m_is_vsync_off = False
        self._m_frame_timer = QTimer(self, singleShot=True, timerType=Qt.TimerType.PreciseTimer)
        self._m_frame_timer.timeout.connect(self._run_due)
        self.m_surface = CRhiSurface(self)
        self.m_container = QWidget.createWindowContainer(self.m_surface, self)
        self.m_container.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.m_container.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.m_container.lower()
        self.m_mirror = CChildMirror(self, self.m_container)
        application = QGuiApplication.instance()
        if application is not None:  # the device goes before Qt's own objects (a bound slot: gone with the view)
            application.aboutToQuit.connect(self.release_device)

    def rhi(self):
        return self.m_widget.rhi() if self.m_widget is not None else self._m_rhi

    def ready(self, ctx: CRhiContext) -> None:
        """The device is made (again, after the window was made anew): the subclass makes its renderer."""

    def released(self, ctx: CRhiContext) -> None:
        """The device goes away (the window is destroyed): the subclass releases its renderer, whose resources are
        this device's."""

    def draw(self, ctx: CRhiContext, screen, size_px: tuple[int, int]) -> None:
        """One frame into ``screen`` (``size_px``)."""

    def update(self) -> None:  # QWidget's name: a frame as soon as the event loop is free
        """A frame when the events queued now are handled: not at the display's next refresh, as Qt's update request
        would, which left the thread idle for half a refresh a frame (``beginFrame`` paces it by the frames in
        flight)."""
        if self.m_widget is not None:
            self.m_widget.update()
            return
        if self._m_is_due:
            return
        self._m_is_due = True
        delay_ms = self.m_pacing.delay_ms(time.perf_counter())  # a capped rate: one precise timer, no spinning
        if delay_ms > 0:
            self._m_frame_timer.start(delay_ms)
        else:
            QTimer.singleShot(0, self, self._run_due)

    def set_pacing(self, is_vsync_off: bool, cap_fps: float) -> None:
        """VSync off (a bench's setting: the swap chain presents without waiting for the display, with tearing) and a
        frame cap in frames a second (0: none). VSync is a swap chain flag, so a changed value makes the chain again at
        the next frame."""
        self.m_cap_fps = max(0.0, float(cap_fps))
        if is_vsync_off != self._m_is_vsync_off:
            self._m_is_vsync_off = is_vsync_off
            self.drop_swap_chain()
        if self.m_cap_fps <= 0:
            self.m_pacing.m_next_at_s = 0.0

    def _run_due(self) -> None:
        self._m_is_due = False
        self.frame_now()

    def resizeEvent(self, event) -> None:  # Qt's name
        super().resizeEvent(event)
        self.m_container.setGeometry(self.rect())
        if self.m_widget is not None:
            self.m_widget.setGeometry(self.rect())

    def event(self, event) -> bool:  # Qt's name: the cursor over the view is the native window's
        if event.type() == QEvent.Type.CursorChange:
            self.m_surface.setCursor(self.cursor())
        return super().event(event)

    # the device
    def _make_device(self) -> CRhiContext:
        """The QRhi and the context, made on first use; ``ready`` is told."""
        if self.m_ctx is None:
            from PySide6.QtGui import QRhiD3D12InitParams  # Qt's Windows builds only

            params = QRhiD3D12InitParams()
            params.enableDebugLayer = os.environ.get(DEBUG_ENV, "") == "1"
            rhi = QRhi.create(QRhi.Implementation.D3D12, params, QRhi.Flag(0), None)
            if rhi is None:
                raise RuntimeError("no Direct3D 12 device for the view's window")
            self._m_rhi, self.m_ctx = rhi, CRhiContext(rhi)
            self.ready(self.m_ctx)
        return self.m_ctx

    def _device_rhi(self) -> QRhi:
        """The device's QRhi; ``RuntimeError`` before ``_make_device`` made it."""
        if self._m_rhi is None:
            raise RuntimeError("the view's device is not made")
        return self._m_rhi

    def _context(self) -> CRhiContext:
        """The device's context; ``RuntimeError`` before ``_make_device`` made it."""
        if self.m_ctx is None:
            raise RuntimeError("the view's device is not made")
        return self.m_ctx

    def _swap_chain(self) -> QRhiSwapChain:
        """The window's swap chain; ``RuntimeError`` before ``_fit_swap_chain`` made it."""
        if self._m_swap_chain is None:
            raise RuntimeError("the view's swap chain is not made")
        return self._m_swap_chain

    def _fit_swap_chain(self) -> bool:
        """The swap chain made on the window's first frame and resized to the window's pixels; False: no frame now."""
        chain = self._m_swap_chain
        if chain is None:
            chain = self._device_rhi().newSwapChain()
            chain.setWindow(self.m_surface)
            if self._m_is_vsync_off:
                chain.setFlags(QRhiSwapChain.Flag.NoVSync)
            if self._m_render_pass is None:
                self._m_render_pass = chain.newCompatibleRenderPassDescriptor()
            chain.setRenderPassDescriptor(self._m_render_pass)
            self._m_swap_chain = chain
        size = chain.surfacePixelSize()
        if size.isEmpty():
            return False
        if size != chain.currentPixelSize() and not chain.createOrResize():
            raise RuntimeError("the view's swap chain was not made")
        return True

    def drop_swap_chain(self) -> None:
        """The swap chain let go (its native window is destroyed: the top-level window was made anew, or it closes);
        the next frame makes one for the new window. The render pass stays: the present pass's pipeline is made for
        it."""
        if self._m_swap_chain is not None:
            self._device_rhi().finish()
            self._m_swap_chain.destroy()
            self._m_swap_chain = self._m_display = None

    def release_device(self) -> None:
        """Everything of the device let go, the renderer's first (the application quits, the device was lost, or the
        owner is done with the view; a later frame makes it all again and tells ``ready``)."""
        if self.m_widget is not None:  # the widget's device: Qt releases it with the widget
            return
        ctx, self.m_ctx = self.m_ctx, None
        if ctx is None:
            return
        self._device_rhi().finish()  # no frame in flight from here on
        try:
            self.released(ctx)
        except Exception as exc:  # pattern: ok (a boundary: the quit signal or a frame; kept in ``failed``)
            self.m_failed = self.m_failed or f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        finally:
            self._release_rest(ctx)

    def _release_rest(self, ctx: CRhiContext) -> None:
        from . import nativegpu  # Windows only

        nativegpu.detach(self._m_rhi)  # the native backend's hold on the device goes before the device
        if self._m_present is not None:
            self._m_present.release()
        self.m_mirror.release()
        ctx.release()
        for resource in (self._m_texture, self._m_grab, self._m_swap_chain, self._m_render_pass):
            if resource is not None:
                resource.destroy()
        self._m_texture = self._m_frame = self._m_grab = self._m_swap_chain = self._m_render_pass = None
        self._m_present = self._m_display = self._m_rhi = None

    # frames
    def frame_now(self) -> None:
        """One frame into the swap chain (Qt's update request): the view's frame into its texture, the present pass,
        and the present; nothing while the window is not exposed. The cap's next start is set when it ends."""
        if self.m_widget is not None:
            self.m_widget.update()
            return
        start = time.perf_counter()
        self._swap_frame(None)
        end = time.perf_counter()
        self.m_pacing.note_work(end - start, end, self.m_cap_fps)

    def _swap_frame(self, grab_size: tuple[int, int] | None):
        """A swap chain frame; ``grab_size``: the view's frame drawn at that size and read back (the present shows the
        last picture again when that is not the window's size). Returns the read-back, or None."""
        if self.m_widget is not None or self._m_is_falling_back or not self.m_surface.isExposed():
            return None
        try:
            self._make_device()
            if not self._fit_swap_chain():
                return None
        except RuntimeError as exc:
            self.m_failed = self.m_failed or str(exc)
            self._fall_back_if_unstarted(str(exc))
            return None
        rhi, chain = self._device_rhi(), self._swap_chain()
        wait_start = time.perf_counter()
        result = rhi.beginFrame(chain)
        self.m_pacing.note_wait((time.perf_counter() - wait_start) * 1000.0)
        if result == QRhi.FrameOpResult.FrameOpSwapChainOutOfDate:
            if not chain.createOrResize():
                self._fall_back_if_unstarted("the view's swap chain was not made again")
            self.m_surface.requestUpdate()
            return None
        if result == QRhi.FrameOpResult.FrameOpDeviceLost:
            self._lose_device()
            return None
        if result != QRhi.FrameOpResult.FrameOpSuccess:
            self._fall_back_if_unstarted("the view's first frame could not begin")
            return None
        try:
            read = self._record(chain.currentFrameCommandBuffer(), grab_size)
        finally:
            ended = rhi.endFrame(chain)
        if ended == QRhi.FrameOpResult.FrameOpDeviceLost:
            self._lose_device()
            return None
        if ended == QRhi.FrameOpResult.FrameOpSuccess:
            self._m_has_presented = True
        return read

    def _fall_back_if_unstarted(self, why: str) -> None:
        """A failure before the first presented frame (a device or swap chain the system refuses): the view becomes a
        ``QRhiWidget`` once the event that found it is done (it cannot change its own window inside it)."""
        if self._m_has_presented or self._m_is_falling_back:
            return
        self._m_is_falling_back = True
        QTimer.singleShot(0, self, lambda: self._fall_back(why))

    def _fall_back(self, why: str) -> None:
        """Let the window's device and native window go and draw as a ``QRhiWidget`` from here on: the renderer's
        ``ready`` and ``released`` are the widget's, and ``fellBack`` says why (the owner puts it in its status bar)."""
        if self.m_widget is not None:
            return
        if self.m_ctx is not None:
            self.release_device()
        elif self._m_swap_chain is not None:
            self.drop_swap_chain()
        self.m_failed = ""
        self.m_container.hide()
        self.m_mirror.release()
        self.m_widget = _CFallbackWidget(self)
        self.m_widget.setGeometry(self.rect())
        self.m_widget.show()
        self.fellBack.emit(why)

    def _lose_device(self) -> None:
        """The device was lost (a driver reset, a GPU hang): as QRhi asks, everything of it goes, and the next frame
        makes a new device and tells ``ready``. A ``QRhiWidget`` does the same on its own."""
        self.release_device()
        self.m_surface.requestUpdate()

    def _record(self, command_buffer, grab_size: tuple[int, int] | None):
        """The view's frame, a grab's read-back and the present pass recorded and run; errors kept in ``failed``."""
        ctx, window_size = self._context(), self._swap_chain().currentPixelSize().toTuple()
        try:
            texture = self._fit_color(window_size)
            if grab_size not in (None, window_size):
                self._m_grab = texture = self._make_color(self._m_grab, grab_size)
        except RuntimeError as exc:  # a texture the device refused: an empty frame, the reason kept
            self.m_failed = self.m_failed or str(exc)
            self._fall_back_if_unstarted(str(exc))
            return None
        screen = ctx.begin(command_buffer, texture)
        size_px = texture.pixelSize().toTuple()
        read = []
        steps = [lambda: self.draw(ctx, screen, size_px)]
        if grab_size is not None:
            steps.append(lambda: read.append(ctx.read_later(screen.color_attachments[0])))
        steps += [self._present, ctx.end]
        for step in steps:
            try:
                step()
            except Exception as exc:  # pattern: ok (a boundary: an error inside Qt's event would vanish; kept)
                if not self.m_failed:
                    self.m_failed = f"{type(exc).__name__}: {exc}"
                    traceback.print_exc()
        return read[0] if read else None

    def _fit_color(self, size_px: tuple[int, int]):
        """The window's frame texture at ``size_px``, and its wrapper for the present pass."""
        made = self._make_color(self._m_texture, size_px)
        if made is not self._m_texture:
            ctx = self._context()
            if self._m_frame is not None:
                ctx.forget(self._m_frame.m_serial)
            self._m_texture = made
            self._m_frame = CTexture(ctx, size_px, 4, native=made, m_serial=rhipass.CRecorder.next_serial())
        return made

    def _make_color(self, texture, size_px: tuple[int, int]):
        """``texture`` while it has ``size_px``, else a new colour texture of that size (the old one let go late)."""
        if texture is not None and texture.pixelSize().toTuple() == size_px:
            return texture
        if texture is not None:
            self._context().later(texture)
        flags = QRhiTexture.Flag.RenderTarget | QRhiTexture.Flag.UsedAsTransferSource
        made = self._device_rhi().newTexture(QRhiTexture.Format.RGBA8, QSize(*size_px), 1, flags)
        if not made.create():
            raise RuntimeError(f"the view's frame {size_px} was not made")
        return made

    def _present(self) -> None:
        """The window's frame texture (the last picture again after a grab of another size) and the child widgets into
        the swap chain's back buffer."""
        ctx = self._context()
        if self._m_present is None:
            self._m_present = CComposite(ctx, PRESENT_FS)
        mirror = self.m_mirror
        mirror.refresh(self.devicePixelRatioF())
        uniforms = {"places": pack_rects(mirror.m_places, MIRRORED), "sources": pack_rects(mirror.m_sources, MIRRORED),
                    "childCount": len(mirror.m_places)}  # fmt: skip
        textures = {"frame": self._m_frame, "children": mirror.texture(ctx)}
        self._m_present.draw(self._fit_display(), textures, uniforms, should_depth_test=False)

    def _fit_display(self) -> CFramebuffer:
        """The swap chain's back buffer as the present pass's framebuffer (its render target this frame)."""
        chain = self._swap_chain()
        size_px = chain.currentPixelSize().toTuple()
        if self._m_display is None or self._m_display.size != size_px:
            self._m_display = CFramebuffer(self._context(), [_CSwapChainTarget(size_px)], None, m_is_display=True)
        # ``rhipass``'s signature: (colour formats, depth, samples, resolve); the swap chain's format named apart
        signature = ((("swap chain", int(chain.format().value)),), False, 1, False)
        target = (chain.currentFrameRenderTarget(), self._m_render_pass, signature)
        self._m_display.m_targets = {(True, None): target, (False, None): target}
        return self._m_display

    def grabFramebuffer(self) -> QImage | None:  # QRhiWidget's name
        """The view's frame drawn now and read back once the GPU ran it (None while the window is not exposed)."""
        if self.m_widget is not None:
            return self.m_widget.grabFramebuffer()
        size = self.m_surface.size() * self.m_surface.devicePixelRatio()
        return self._grab((size.width(), size.height()))

    def picture(self, width_px: int, height_px: int) -> QImage | None:
        """One frame at ``width_px`` x ``height_px`` as a ``QImage`` (None while the window is not exposed: a hidden
        view keeps its place and size, as ``rhiview.CRhiView.picture``)."""
        if self.m_widget is not None:
            return self.m_widget.picture(width_px, height_px)
        return self._grab((width_px, height_px))

    def _grab(self, size_px: tuple[int, int]) -> QImage | None:
        result = self._swap_frame(size_px)
        if result is None:
            return None
        rhi = self._device_rhi()
        rhi.finish()  # the frame's GPU work done: its read-backs are filled
        size, data = result.pixelSize, bytes(result.data)  # the image below reads ``data`` until it is copied
        image = QImage(data, size.width(), size.height(), QImage.Format.Format_RGBA8888_Premultiplied)
        return image.mirrored() if rhi.isYUpInFramebuffer() else image.copy()
