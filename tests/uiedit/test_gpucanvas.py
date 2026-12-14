"""The GPU backend on a standalone OpenGL context (skipped without one): blending in linear light into a float
target, a hard mask, the composite over a flat scene, a text, and the measure against another picture."""

from __future__ import annotations

import numpy as np
import pytest

from annotoolbox.uicore import uvmap
from annotoolbox.uicore.drawlist import SPictureRef
from annotoolbox.uicore.picturedecode import SPicture
from annotoolbox.uicore.textstyle import STextStyle
from annotoolbox.uiengine.layout import SClip, SDrawItem, SFrame

moderngl = pytest.importorskip("moderngl")
gpucanvas = pytest.importorskip("annotoolbox.uiedit.gpucanvas")
phoenixdraw = pytest.importorskip("annotoolbox.uiedit.phoenixdraw")
qt_core, qt_gui = pytest.importorskip("PySide6.QtCore"), pytest.importorskip("PySide6.QtGui")
WHITE = SPicture("white", np.full((4, 4, 4), 255, np.uint8))


class FakePictures:
    """Every image asset as a white picture."""

    def get(self, ref, size_px):
        return WHITE


@pytest.fixture(scope="module")
def gpu():
    try:
        ctx = moderngl.create_standalone_context()
    except Exception as exc:  # pattern: ok (no OpenGL driver on this machine: the test is skipped)
        pytest.skip(f"no OpenGL context: {exc}")
    backend = gpucanvas.CGpuCanvas(ctx)
    yield backend
    backend.release()
    ctx.release()


def _box(x: float, width: float, color, alpha: float = 1.0, clips=()) -> SDrawItem:
    return SDrawItem("image", (1.0, 0.0, 0.0, 1.0, x, 0.0), (width, 32.0), color, alpha, picture=SPictureRef("white", "white"),
                     clips=list(clips))  # fmt: skip


def test_blending_happens_in_linear_light(gpu):
    frame = SFrame((64.0, 32.0), items=[_box(0.0, 64.0, (255, 0, 0)), _box(0.0, 32.0, (0, 0, 255), 0.5)])
    ui = gpu.render(frame, FakePictures(), (64, 32), phoenixdraw.DRAWING)
    assert ui[16, 8] == pytest.approx((0.5, 0.0, 0.5, 1.0), abs=2e-3)
    assert ui[16, 48] == pytest.approx((1.0, 0.0, 0.0, 1.0), abs=2e-3)
    shown = gpucanvas.composite(ui)
    assert tuple(shown[16, 8]) == (188, 0, 188)  # a painter blending display values shows (128, 0, 128)


def test_a_hard_mask_cuts_and_the_composite_shows_the_scene(gpu):
    viewport = SClip((1.0, 0.0, 0.0, 1.0, 48.0, 0.0), (16.0, 32.0))
    frame = SFrame((64.0, 32.0), items=[_box(0.0, 64.0, (0, 255, 0), clips=[viewport])])
    ui = gpu.render(frame, FakePictures(), (128, 64), phoenixdraw.DRAWING)
    assert ui[32, 40, 3] == 0.0 and ui[32, 120, 3] == pytest.approx(1.0)
    scene = np.full((64, 128, 3), 255, np.uint8)
    shown = gpucanvas.composite(ui, scene)
    assert tuple(shown[32, 40]) == (255, 255, 255) and tuple(shown[32, 120]) == (0, 255, 0)


def test_a_text_is_drawn_by_the_painter_where_its_box_is(gpu, qt, monkeypatch):
    def fill(painter_canvas, item):  # the painter's text stands in as its box filled: no font is needed
        painter_canvas.m_p.setTransform(gpucanvas.canvas.qtransform(item.matrix) * painter_canvas.m_base)
        painter_canvas.m_p.fillRect(qt_core.QRectF(0.0, 0.0, *item.size), qt_gui.QColor(255, 255, 255))

    monkeypatch.setattr(gpucanvas.canvas.CPainterCanvas, "text", fill)
    style = STextStyle(size=24.0, color=(255, 255, 255))
    frame = SFrame((128.0, 32.0), items=[SDrawItem("text", (1.0, 0.0, 0.0, 1.0, 32.0, 8.0), (64.0, 16.0), text="HH",
                                                   style=style)])  # fmt: skip
    ui = gpu.render(frame, None, (128, 32), phoenixdraw.DRAWING)
    assert ui[16, 64] == pytest.approx((1.0, 1.0, 1.0, 1.0), abs=2e-3)
    assert ui[16, 16, 3] == 0.0 and ui[2, 64, 3] == 0.0 and ui[16, 110, 3] == 0.0


def test_the_ink_of_a_text_picture_is_cropped_and_keeps_its_place():
    texels = np.zeros((10, 20, 4), np.float32)
    texels[3:5, 6:9, 3] = 1.0
    cropped, left, top = gpucanvas.ink_of(texels, 100, 50)
    assert cropped.shape == (2, 3, 4) and (left, top) == (106, 53)
    assert cropped.base is not None  # a view: no copy of the padding or of the ink


def test_a_text_picture_without_ink_draws_nothing():
    assert gpucanvas.ink_of(np.zeros((6, 6, 4), np.float32), 0, 0)[0] is None


def test_a_text_is_uploaded_without_its_padding(gpu, qt, monkeypatch):
    def fill(painter_canvas, item):
        painter_canvas.m_p.setTransform(gpucanvas.canvas.qtransform(item.matrix) * painter_canvas.m_base)
        painter_canvas.m_p.fillRect(qt_core.QRectF(0.0, 0.0, *item.size), qt_gui.QColor(255, 255, 255))

    monkeypatch.setattr(gpucanvas.canvas.CPainterCanvas, "text", fill)
    sizes: list[tuple[int, int]] = []
    texture_of = gpu.m_ctx.texture

    class Spy:
        def __getattr__(self, name):
            return getattr(gpu.m_ctx, name)

        def texture(self, size, *arguments, **keywords):
            sizes.append(tuple(size))
            return texture_of(size, *arguments, **keywords)

    spy = Spy()
    style = STextStyle(size=24.0, color=(255, 255, 255))
    frame = SFrame((256.0, 64.0), items=[SDrawItem("text", (1.0, 0.0, 0.0, 1.0, 64.0, 16.0), (64.0, 16.0), text="HH",
                                                   style=style)])  # fmt: skip
    canvas_on_spy = gpucanvas.CGpuCanvas(spy)
    try:
        ui = canvas_on_spy.render(frame, None, (256, 64), phoenixdraw.DRAWING)
    finally:
        canvas_on_spy.release()
    assert (64, 16) in sizes  # the text's own box, not the padded picture (192 x 48 at most here)
    assert ui[24, 96] == pytest.approx((1.0, 1.0, 1.0, 1.0), abs=2e-3) and ui[4, 96, 3] == 0.0


def test_a_soft_mask_clamps_at_its_edge_though_its_picture_was_drawn_tiled_before(gpu):
    edge = np.zeros((1, 2, 4), np.uint8)
    edge[0, 1] = 255  # clear on the left, solid on the right

    class EdgePictures:
        def get(self, ref, size_px):
            return SPicture("edge", edge) if ref.origin == "edge" else WHITE

    tiled = SDrawItem("image", (1.0, 0.0, 0.0, 1.0, 0.0, 40.0), (40.0, 8.0), (255, 255, 255), picture=SPictureRef("edge", "edge"),
                      uv=uvmap.uv_map((0.0, 0.0), (2.0, 1.0), 0.0, True, (2.0, 1.0), uvmap.REPEAT))  # fmt: skip
    mask = SClip((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (40.0, 32.0), soft={"AlphaThreshold": 0.0, "AlphaGradient": 1.0},
                 picture=SPictureRef("edge", "edge"))  # fmt: skip
    masked = SDrawItem("image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (40.0, 32.0), (255, 255, 255), picture=SPictureRef("white", "white"),
                       clips=[mask])  # fmt: skip
    ui = gpu.render(SFrame((40.0, 48.0), items=[tiled, masked]), EdgePictures(), (40, 48), phoenixdraw.DRAWING)
    assert ui[16, 0, 3] < 0.05 and ui[16, 39, 3] == pytest.approx(1.0, abs=2e-3)  # not the right column wrapped round


def test_the_eighth_soft_mask_is_sampled_as_the_first(gpu):
    clear = SPicture("clear", np.zeros((4, 4, 4), np.uint8))

    class MaskPictures:
        def get(self, ref, size_px):
            return clear if ref.origin == "clear" else WHITE

    soft = {"AlphaThreshold": 0.0, "AlphaGradient": 1.0}
    masks = [SClip((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (32.0, 32.0), soft=soft, picture=SPictureRef(name, name))
             for name in ["white"] * (gpucanvas.MAX_SOFT - 1) + ["clear"]]  # fmt: skip
    assert gpucanvas.MAX_SOFT == 8  # as many as the game's draw call holds
    ui = gpu.render(SFrame((32.0, 32.0), items=[_box(0.0, 32.0, (255, 255, 255), clips=masks)]), MaskPictures(),
                    (32, 32), phoenixdraw.DRAWING)  # fmt: skip
    assert ui[16, 16, 3] == 0.0  # the last mask's clear picture hides the box


def test_measure_counts_pixels_within_the_tolerance():
    first = np.zeros((2, 2, 3), np.uint8)
    second = first.copy()
    second[0, 0] = (10, 0, 0)
    found = gpucanvas.measure(first, second)
    assert found.largest == 10.0 and found.share_within == 0.75
    with pytest.raises(ValueError):
        gpucanvas.measure(first, np.zeros((3, 2, 3), np.uint8))
