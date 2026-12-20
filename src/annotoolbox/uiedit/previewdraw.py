"""The preview's drawing backends: a placed frame drawn by the GPU backend, the reference backend (linear light, glyphs
from their curves) or Qt's painter into a picture of the preview's size, meant to run off the window's thread.

``draw(request, backend)`` (the request carries the engine's ``SDrawing``) gives the picture and the backend that drew it; ``EBackend`` names the choice (View >
Drawing). The GPU runs on one thread of its own that keeps its OpenGL context (``gpu_state``: there, and within the
tolerance against the reference, else why not); where it is missing or fails, the reference draws. docs/apps/ui-editor.md
"The preview"; the backends are docs/ui/phoenix-engine.md section 3.2.
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from ..models.textures import mipchain
from ..uicore import lightspace
from ..uicore.drawlist import EBlend, SClip, SDrawItem, SFrame, SPictureRef
from ..uicore.interfaces import IPictureSource, SDrawing
from ..uicore.matrices import IDENTITY
from ..uicore.picturedecode import SPicture
from . import canvas, gpucanvas, linearcanvas, worldscene
from .worldscene import CScene

MAX_SIDE_PX = 4096  # [I] the largest side of a preview picture: a closer zoom enlarges it (memory and time)


class EBackend(Enum):
    """What draws the preview: the GPU where it is there and holds the reference (``AUTOMATIC``), one backend, or
    Qt's painter in display colour (the quickest, and what draws while a picture is made)."""

    AUTOMATIC = "automatic"
    GPU = "gpu"
    REFERENCE = "reference"
    PAINTER = "painter"


@dataclass(frozen=True)
class SDrawRequest:
    """One picture of the preview: the frame, its pictures, the picture's size in pixels, the engine's drawing, the
    effects' time, the 3D scene behind (None: the flat ``background``), and the reference backend's pictures kept from the last one."""

    frame: SFrame
    pictures: IPictureSource | None
    size_px: tuple[int, int]
    drawing: SDrawing
    seconds: float = 0.0
    world: CScene | None = None
    background: tuple[int, int, int] = (38, 38, 44)
    kept: linearcanvas.CKept | None = field(default=None, compare=False)


@dataclass(frozen=True)
class SGpuState:
    """Whether the GPU backend draws (``is_ready``), and why not (``reason``) or how near the reference it came."""

    is_ready: bool
    reason: str = ""
    difference: gpucanvas.SDifference | None = None


def picture_size(frame_size: tuple[float, float], zoom: float) -> tuple[int, int]:
    """The pixels a frame is drawn at for ``zoom`` (the preview's zoom times the screen's pixel ratio), at most
    ``MAX_SIDE_PX`` on its longer side."""
    width, height = max(frame_size[0] * zoom, 1.0), max(frame_size[1] * zoom, 1.0)
    shrink = min(1.0, MAX_SIDE_PX / max(width, height))
    return max(1, round(width * shrink)), max(1, round(height * shrink))


class CGpuWorker:
    """The GPU backend on one thread of its own: an OpenGL context belongs to the thread that made it."""

    def __init__(self) -> None:
        self._m_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ui-gpu")
        self._m_canvas: gpucanvas.CGpuCanvas | None = None
        self._m_state: SGpuState | None = None
        self._m_lock = threading.Lock()

    def state(self, drawing: SDrawing) -> SGpuState:
        """The backend's state, probed once (a context opened, a probe frame held against the reference, drawn with
        ``drawing``: the probe has no text and no effects)."""
        with self._m_lock:
            if self._m_state is None:
                self._m_state = self._m_pool.submit(self._probe, drawing).result()
            return self._m_state

    def _probe(self, drawing: SDrawing) -> SGpuState:
        try:
            self._m_canvas = gpucanvas.CGpuCanvas(gpucanvas.open_context())
        except Exception as error:  # pattern: ok (no moderngl, no driver, no display: the reference draws instead)
            return SGpuState(False, f"{type(error).__name__}: {error}")
        frame, pictures = probe_frame()
        reference = linearcanvas.render_target([frame], pictures, (96, 64), drawing)
        reference = lightspace.display(lightspace.compose(reference))
        found = lightspace.display(lightspace.compose(self._m_canvas.render(frame, pictures, (96, 64), drawing)))
        difference = gpucanvas.measure(found, reference)
        if not gpucanvas.is_within(difference):
            return SGpuState(False, f"off the reference: {difference.share_within:.1%} within", difference)
        return SGpuState(True, difference=difference)

    def render(self, request: SDrawRequest) -> np.ndarray:
        """The UI target of a request on the GPU (``gpucanvas.CGpuCanvas.render``)."""
        return self._m_pool.submit(self._render, request).result()

    def _render(self, request: SDrawRequest) -> np.ndarray:
        if self._m_canvas is None:
            raise RuntimeError("the GPU backend is not there")
        return self._m_canvas.render(
            request.frame, request.pictures, request.size_px, request.drawing, request.seconds, request.world
        )

    def forget(self) -> None:
        """Drop the kept textures after the drawing that runs now (another game's pictures may share keys)."""

        def drop() -> None:
            if self._m_canvas is not None:
                self._m_canvas.forget()

        self._m_pool.submit(drop)

    def close(self) -> None:
        def release() -> None:
            if self._m_canvas is not None:
                self._m_canvas.release()
                self._m_canvas.m_ctx.release()
                self._m_canvas = None

        self._m_pool.submit(release).result()
        self._m_pool.shutdown()


_g_gpu: list[CGpuWorker] = []  # the one GPU worker, made on first use (``reset`` closes it)
_LOCK = threading.Lock()


def gpu_worker() -> CGpuWorker:
    with _LOCK:
        if not _g_gpu:
            _g_gpu.append(CGpuWorker())
        return _g_gpu[0]


def gpu_state(drawing: SDrawing) -> SGpuState:
    """Whether the GPU backend draws here, probed once (it may take a moment: call it off the window's thread)."""
    return gpu_worker().state(drawing)


def forget_pictures() -> None:
    """The GPU's textures dropped where it runs (another game was opened); nothing where it has not started."""
    with _LOCK:
        workers = list(_g_gpu)
    for worker in workers:
        worker.forget()


def reset() -> None:
    """Close the GPU worker and its context (the tests, the window closing)."""
    with _LOCK:
        workers, _g_gpu[:] = list(_g_gpu), []
    for worker in workers:
        worker.close()


def chosen(backend: EBackend, drawing: SDrawing) -> EBackend:
    """The backend that draws for a choice: the GPU where it is ready, else the reference."""
    if backend in (EBackend.AUTOMATIC, EBackend.GPU):
        return EBackend.GPU if gpu_state(drawing).is_ready else EBackend.REFERENCE
    return backend


def draw(request: SDrawRequest, backend: EBackend) -> tuple[QImage, EBackend]:
    """The picture of a request and the backend that drew it; a GPU that fails leaves the drawing to the reference."""
    used = chosen(backend, request.drawing)
    if used is EBackend.PAINTER:
        return _painter(request), used
    ui, used = _target(request, used)
    return _shown(ui, request), used


def _target(request: SDrawRequest, used: EBackend) -> tuple[np.ndarray, EBackend]:
    """The UI target from the GPU, or from the reference where the GPU is not chosen or fails."""
    if used is EBackend.GPU:
        try:
            return gpu_worker().render(request), used
        except Exception:  # pattern: ok (a driver that fails mid-session: the reference draws this picture)
            pass
    ui = linearcanvas.render_target(
        [request.frame],
        request.pictures,
        request.size_px,
        request.drawing,
        request.seconds,
        request.world,
        request.kept,
    )
    return ui, EBackend.REFERENCE


def layer(request: SDrawRequest, backend: EBackend) -> tuple[QImage, EBackend]:
    """The picture of a request with no scene behind: transparent where the UI draws nothing, for scenes laid over
    each other in display colour (the mirror's stack) [I: the game composes them in one target]."""
    used = chosen(backend, request.drawing)
    if used is EBackend.PAINTER:
        zoom = _painter_zoom(request, 1)
        image = canvas.render(
            request.frame, request.pictures, request.drawing, zoom, (0, 0, 0, 0), request.seconds, request.world
        )
        return image, used
    ui, used = _target(request, used)
    rgba = np.empty(ui.shape, np.uint8)  # the composite shows the premultiplied colour at the UI's alpha
    rgba[..., :3] = lightspace.display(ui[..., :3])
    rgba[..., 3] = np.round(np.clip(ui[..., 3], 0.0, 1.0) * 255.0)
    height, width = rgba.shape[:2]
    return QImage(rgba.tobytes(), width, height, 4 * width, QImage.Format.Format_RGBA8888).copy(), used


def _shown(ui: np.ndarray, request: SDrawRequest) -> QImage:
    """The UI target laid over the scene behind as the game's composite does, as an 8-bit picture."""
    rgb = np.ascontiguousarray(lightspace.display(lightspace.compose(ui, _scene(request))))
    height, width = rgb.shape[:2]
    return QImage(rgb.tobytes(), width, height, rgb.strides[0], QImage.Format.Format_RGB888).copy()


def _scene(request: SDrawRequest) -> np.ndarray:
    """What stands behind the UI in linear light at the picture's size: the 3D scene, or the flat background."""
    width, height = request.size_px
    if request.world is None:
        return np.broadcast_to(lightspace.tint(request.background), (height, width, 3))
    image = (
        worldscene.to_qimage(request.world)
        .scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        .convertToFormat(QImage.Format.Format_RGB888)
    )
    texels = np.frombuffer(image.constBits(), np.uint8).reshape(height, image.bytesPerLine())[:, : 3 * width]
    return mipchain.srgb_to_linear(texels.reshape(height, width, 3))


def _painter(request: SDrawRequest) -> QImage:
    """Qt's painter in display colour (``canvas.render``) at the request's size."""
    zoom = _painter_zoom(request, 0)
    return canvas.render(
        request.frame, request.pictures, request.drawing, zoom, request.background, request.seconds, request.world
    )


def _painter_zoom(request: SDrawRequest, axis: int) -> float:
    """The painter's zoom from the frame to the request's size along ``axis``; 1 for a frame of no size there (a
    scene file may state no height)."""
    side = request.frame.size[axis]
    return request.size_px[axis] / side if side > 0 else 1.0


class CProbePictures:
    """The probe frame's one picture: a gradient with a soft edge, for every image."""

    def __init__(self) -> None:
        ramp = np.linspace(0, 255, 16, dtype=np.float32)
        rgba = np.empty((16, 16, 4), np.uint8)
        rgba[..., 0], rgba[..., 1] = ramp[None, :], ramp[:, None]
        rgba[..., 2], rgba[..., 3] = 200, np.clip(ramp[None, :] * 2, 0, 255)
        self.m_picture = SPicture("probe-gradient", rgba)

    def get(self, ref, size_px=(0.0, 0.0)) -> SPicture:
        return self.m_picture

    def sample(self, slot: str, size_px=(0.0, 0.0)) -> SPicture:
        return self.m_picture


def probe_frame() -> tuple[SFrame, CProbePictures]:
    """A small frame of what the backends must agree on: a tinted picture, a half-transparent box over it, an
    additive one, a hard mask and a nine-slice."""
    mask = SClip((1.0, 0.0, 0.0, 1.0, 56.0, 8.0), (32.0, 48.0))
    items = [
        SDrawItem("image", IDENTITY, (96.0, 64.0), (200, 180, 255), 1.0, picture=SPictureRef("probe")),
        SDrawItem(
            "image", (1.0, 0.0, 0.0, 1.0, 8.0, 8.0), (40.0, 40.0), (255, 64, 32), 0.5, picture=SPictureRef("probe")
        ),
        SDrawItem(
            "image",
            (1.0, 0.0, 0.0, 1.0, 24.0, 24.0),
            (40.0, 32.0),
            (40, 90, 160),
            0.8,
            EBlend.ADD,
            picture=SPictureRef("probe"),
        ),
        SDrawItem(
            "image",
            (1.0, 0.0, 0.0, 1.0, 48.0, 0.0),
            (48.0, 64.0),
            (90, 220, 90),
            1.0,
            picture=SPictureRef("probe"),
            clips=[mask],
        ),  # fmt: skip
        SDrawItem(
            "image",
            (1.0, 0.0, 0.0, 1.0, 4.0, 44.0),
            (88.0, 16.0),
            (255, 255, 255),
            1.0,
            picture=SPictureRef("probe"),
            nine=(0.25, 0.25, 0.25, 0.25),
        ),  # fmt: skip
    ]
    return SFrame((96.0, 64.0), items), CProbePictures()
