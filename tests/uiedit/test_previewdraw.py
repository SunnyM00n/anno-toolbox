"""The preview's drawing backends (uiedit/previewdraw): the reference draws in linear light over the scene behind,
the painter in display colour, the GPU holds the reference on the probe frame (skipped without an OpenGL context), and
a GPU that is not there leaves the drawing to the reference."""

from __future__ import annotations

import os

import pytest

from annotoolbox.uicore.drawlist import SPictureRef
from annotoolbox.uiengine.layout import IDENTITY, SDrawItem, SFrame

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
previewdraw = pytest.importorskip("annotoolbox.uiedit.previewdraw")
phoenixdraw = pytest.importorskip("annotoolbox.uiedit.phoenixdraw")
EBackend, SDrawRequest = previewdraw.EBackend, previewdraw.SDrawRequest


@pytest.fixture
def qt():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _half_box() -> SFrame:
    """A white box at half alpha over the left half of a 40 by 20 frame (no picture: the stand-in grey)."""
    return SFrame(
        (40.0, 20.0),
        [SDrawItem("image", IDENTITY, (20.0, 20.0), (255, 255, 255), 0.5, picture=SPictureRef("none", "none"))],
    )


def test_a_picture_is_sized_by_the_zoom_and_capped():
    assert previewdraw.picture_size((1920.0, 1080.0), 0.5) == (960, 540)
    width, height = previewdraw.picture_size((1920.0, 1080.0), 8.0)
    assert max(width, height) == previewdraw.MAX_SIDE_PX and abs(width / height - 16 / 9) < 0.01


def test_the_reference_and_the_painter_draw_over_the_background(qt, monkeypatch):
    monkeypatch.setattr(previewdraw, "gpu_state", lambda drawing: previewdraw.SGpuState(False, "none here"))
    request = SDrawRequest(_half_box(), None, (40, 20), phoenixdraw.DRAWING, background=(0, 0, 0))
    image, used = previewdraw.draw(request, EBackend.AUTOMATIC)
    assert used is EBackend.REFERENCE and (image.width(), image.height()) == (40, 20)
    left, right = image.pixelColor(5, 10), image.pixelColor(35, 10)
    assert right.red() == 0 and left.red() > 0  # the box, half over black; nothing on the right
    painted, used = previewdraw.draw(request, EBackend.PAINTER)
    assert used is EBackend.PAINTER and painted.pixelColor(35, 10).red() == 0
    assert painted.pixelColor(5, 10).red() != left.red()  # display colour blends otherwise than linear light


def test_a_layer_is_transparent_where_the_ui_draws_nothing(qt, monkeypatch):
    monkeypatch.setattr(previewdraw, "gpu_state", lambda drawing: previewdraw.SGpuState(False))
    image, used = previewdraw.layer(SDrawRequest(_half_box(), None, (40, 20), phoenixdraw.DRAWING), EBackend.REFERENCE)
    assert used is EBackend.REFERENCE
    assert image.pixelColor(35, 10).alpha() == 0 and image.pixelColor(5, 10).alpha() in (127, 128)


def test_the_painter_draws_a_frame_of_no_height_at_its_own_size(qt):
    request = SDrawRequest(
        SFrame((40.0, 0.0), []), None, (40, 20), phoenixdraw.DRAWING
    )  # a scene file that states no height
    for draw in (previewdraw.layer, previewdraw.draw):
        image, used = draw(request, EBackend.PAINTER)
        assert used is EBackend.PAINTER and (image.width(), image.height()) == (40, 1)


def test_the_gpu_holds_the_reference_on_the_probe_frame(qt):
    pytest.importorskip("moderngl")
    try:
        state = previewdraw.gpu_state(phoenixdraw.DRAWING)
    finally:
        previewdraw.reset()
    if not state.is_ready and state.difference is None:
        pytest.skip(f"no OpenGL context: {state.reason}")
    assert state.is_ready and state.difference.share_within >= 0.98
