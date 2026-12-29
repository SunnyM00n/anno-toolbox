"""The island view on Qt's QRhi (Direct3D 12, 11, Vulkan or QRhi's OpenGL) without the tools: ``CRhiViewBase`` is what
every QRhi island view shares (the frame, the device's coming and going, the click's id picture) over ``islandview``'s
base view, and ``CReadOnlyIslandView3D`` is the view that only shows an island (the picture behind the UI editor's
preview). ``desktoprhiview`` builds the editing views on the same mixin.
A click picks from the id picture as on OpenGL: drawn in a frame of its own and read back when that frame is done.
docs/apps/island-editor.md, "The renderer"; docs/rendering/performance.md section 6.7.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Signal

from ...render import rhiview
from .islandview import CIslandViewBase


class CRhiViewBase(CIslandViewBase):
    """What both QRhi views share: the frame, the device's coming and going and the click's id picture."""

    if TYPE_CHECKING:

        def picture(self, width_px: int, height_px: int): ...
        def grabFramebuffer(self): ...

    def _setup_rhi(self) -> None:

        self._setup()
        # (size, x, y) to draw the id picture of in the next frame
        self._m_pick: tuple[tuple[int, int], float, float] | None = None
        self._m_picked: tuple | None = None  # (its readback, the batches' table)

    def makeCurrent(self) -> None:  # QRhi has no current context: resources are freed at the next frame's end
        pass

    def doneCurrent(self) -> None:
        pass

    def ready(self, ctx) -> None:
        self.m_renderer = None  # its resources were the old device's (the widget moved to another window)

    def released(self, ctx) -> None:
        """The device goes away (the widget moved to another window, its window closes): the renderer's resources
        are that device's and are released with it, and so is a pick still waiting for its readback."""
        self._m_pick = self._m_picked = None
        self._release_renderer()

    def draw(self, ctx, screen, size_px: tuple[int, int]) -> None:
        self._frame(ctx, screen, *size_px)
        if self._m_pick is not None and self.m_renderer is not None:
            texture, table = self.m_renderer.pick_draw(self.m_camera, *self._m_pick, self.m_opts)
            self._m_picked = (ctx.read_later(texture), table)
        self._m_pick = None

    def gpu_pick(self, size_px: tuple[int, int], x: float, y: float):
        """The id picture drawn in a frame of its own and read back once that frame is done (QRhi's readbacks
        arrive after the frame: the grab waits for it)."""
        self._ask_pick(size_px, x, y)
        if self.isVisible():
            self.grabFramebuffer()
        else:
            self.picture(*size_px)
        if self._m_picked is None or self.m_renderer is None:
            return None
        result, table = self._m_picked
        self._m_picked = None
        data = bytes(result.data)
        return self.m_renderer.picked(data, table) if len(data) >= 4 else None

    def _ask_pick(self, size_px: tuple[int, int], x: float, y: float) -> None:
        """The next frame draws the id picture at ``x``, ``y``; the last one's readback is dropped."""
        self._m_pick, self._m_picked = (size_px, x, y), None


class CReadOnlyIslandView3D(CRhiViewBase, rhiview.CRhiView):
    """The view on a QRhi backend as a ``QRhiWidget`` that shows an island and takes no tool's input."""

    status = Signal(str)

    def __init__(self, parent=None, backend: str = "d3d12") -> None:
        rhiview.CRhiView.__init__(self, backend, parent)
        self._setup_rhi()
