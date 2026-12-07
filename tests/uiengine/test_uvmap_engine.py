"""A picture's part as the placing and both drawing backends take it: a widget's values made into a part
(``layoutrules.uv_part``), and the painter and the GPU batches agreeing on it (``uicore/uvmap``)."""

from __future__ import annotations

import os
from types import SimpleNamespace

import numpy as np
import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import IMAGE, UIEDIT_VERSIONS, scene_instance

from annotoolbox.formats import phoenixedit
from annotoolbox.uicore import gpubatch, uvmap
from annotoolbox.uicore.drawlist import SDrawItem, SFrame, SPictureRef
from annotoolbox.uicore.picturedecode import SPicture
from annotoolbox.uiengine import effects, layoutrules


def test_a_widgets_stored_and_written_values_make_its_part():
    node = {"fields": {}}

    class Ctx:
        def root(self, key):
            return None

    stored = layoutrules.uv_part(Ctx(), node, {})
    assert stored == uvmap.uv_map((0.0, 0.0), (1.0, 1.0), 0.0, True, (64.0, 64.0))
    written = layoutrules.uv_part(
        Ctx(), node, {(0x80000039,): (2.0, 1.0), (0x8000003A,): 180.0, (0x8000004E,): uvmap.REPEAT}
    )
    assert written.address == uvmap.REPEAT and written.matrix == pytest.approx((-2.0, 0.0, 0.0, -1.0, 1.5, 1.0))


def test_the_stored_filtering_changes_nothing_in_the_part():
    """The game's UI shader (phoenix_gui.fx) samples every picture anisotropically: ``TextureFiltering`` 0, 1, 2 and 3
    on the widget or its asset draw the same, so the part does not carry it."""
    image = scene_instance("c19f99dd", "Picture")
    asset = phoenixedit.image_asset(SCHEMA, IMAGE, "data/ui/test.png", (64.0, 32.0), UIEDIT_VERSIONS)

    class Ctx:
        def root(self, key):
            return asset

    stored = layoutrules.uv_part(Ctx(), image, {})
    for value in (0, 1, 2, 3):
        phoenixedit.set_field(asset, "TextureFiltering", value)
        phoenixedit.set_field(image, "TextureFiltering", value)
        assert layoutrules.uv_part(Ctx(), image, {}) == stored


def test_the_address_modes_follow_the_shaders_rule_and_a_sample_always_blends():
    """File 0 is a transparent border, 1 clamp, 2 repeat, and any other value (4) clamps, as the shader's default case."""
    image = scene_instance("c19f99dd", "Picture")

    class Ctx:
        def root(self, key):
            return None

    modes = {}
    for value in (0, 1, 2, 3, 4):
        phoenixedit.set_field(image, "TextureAddressingMode", value)
        modes[value] = layoutrules.uv_part(Ctx(), image, {}).address
    assert modes == {0: uvmap.BORDER, 1: uvmap.CLAMP, 2: uvmap.REPEAT, 3: uvmap.CLAMP, 4: uvmap.CLAMP}
    rgba = np.zeros((1, 2, 4), np.uint8)
    rgba[0, 0], rgba[0, 1] = (255, 0, 0, 255), (0, 0, 255, 255)
    u, v = np.array([0.45, 0.55, 0.3]), np.full(3, 0.5)
    blended = uvmap.sample(rgba, u, v, uvmap.CLAMP)
    assert 0 < blended[0, 0] < 255 and 0 < blended[1, 2] < 255
    wrapped = uvmap.sample(rgba, np.array([-0.2, 1.4]), np.full(2, 0.5), uvmap.REPEAT)[:, 2]
    assert wrapped.tolist() == pytest.approx([230, 76], abs=1)  # the far column blends in
    assert uvmap.sample(rgba, np.array([-0.2]), np.array([0.5]), uvmap.BORDER)[0, 3] == 0


def test_a_uvscale_copied_from_the_own_scale_takes_the_scale_the_layout_gave():
    """The stretched patterns: ``Assign Scale -> UVScale`` on one picture, its Scale set by the layout; a mirrored
    widget keeps its sign, a part bound alone changes alone, other pictures stay as stored."""
    own = SimpleNamespace(kind="path", instance="g", ids=[0x80000035], field=1)
    into = SimpleNamespace(kind="path", instance="g", ids=[0x80000039], field=1)
    element = SimpleNamespace(kind="image", guid="g", node={"fields": {}})

    def graph(source, target):
        binding = SimpleNamespace(op_name="Assign", sources=[source], targets=[target])
        return SimpleNamespace(touching=lambda guid: [binding])

    got = layoutrules.follow_scale(graph(own, into), element, {(0x80000035,): (-1.0, 1.0)}, (3.0, 0.5))
    assert got[(0x80000039,)] == (-3.0, 0.5)
    x_part = SimpleNamespace(**{**vars(own), "field": 2}), SimpleNamespace(**{**vars(into), "field": 2})
    assert layoutrules.follow_scale(graph(*x_part), element, {}, (3.0, 0.5))[(0x80000039,)] == (3.0, 1.0)
    elsewhere = SimpleNamespace(**{**vars(own), "instance": "other"})
    assert layoutrules.follow_scale(graph(elsewhere, into), element, {}, (3.0, 0.5)) == {}


# both drawing backends


def _quadrants() -> SPicture:
    """Left half red, right half blue."""
    rgba = np.zeros((8, 8, 4), np.uint8)
    rgba[:, :4] = (255, 0, 0, 255)
    rgba[:, 4:] = (0, 0, 255, 255)
    return SPicture("halves", rgba)


class _Pictures:
    def get(self, ref=None, size_px=(0.0, 0.0)):
        return _quadrants()


def _drawn(uv: uvmap.SUv, nine=None) -> np.ndarray:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from annotoolbox.uiedit import canvas, phoenixdraw

    item = SDrawItem(
        "image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (32.0, 32.0), picture=SPictureRef("halves", "halves"), uv=uv, nine=nine
    )
    image = canvas.render(SFrame((32.0, 32.0), [item]), _Pictures(), phoenixdraw.DRAWING, background=(0, 0, 0))
    return np.array(
        [
            [image.pixelColor(x, 16).getRgb()[:3] for x in (4, 28)],
            [image.pixelColor(16, y).getRgb()[:3] for y in (4, 28)],
        ]
    )  # left and right, top and bottom


RED, BLUE, BLACK = [255, 0, 0], [0, 0, 255], [0, 0, 0]


def test_the_painter_turns_a_picture():
    turned = _drawn(uvmap.uv_map((0.0, 0.0), (1.0, 1.0), 90.0, True, (1.0, 1.0)))
    assert turned[1].tolist() == [BLUE, RED]  # the right half is now on top


def test_the_painter_reads_past_the_edge_by_the_address_mode():
    shifted = {
        mode: _drawn(uvmap.uv_map((8.0, 0.0), (1.0, 1.0), 0.0, True, (8.0, 8.0), mode))
        for mode in (uvmap.BORDER, uvmap.CLAMP, uvmap.REPEAT)
    }  # the part starts where the picture ends
    assert shifted[uvmap.BORDER][0].tolist() == [BLACK, BLACK]
    assert shifted[uvmap.CLAMP][0].tolist() == [BLUE, BLUE]
    assert shifted[uvmap.REPEAT][0].tolist() == [RED, BLUE]


def test_the_painter_cuts_a_nine_slice_by_the_part():
    right_half = uvmap.uv_map((2.0, 0.0), (0.5, 1.0), 0.0, True, (8.0, 8.0))
    shown = _drawn(right_half, (0.25, 0.25, 0.25, 0.25))
    assert shown[0].tolist() == [BLUE, BLUE]


def _beside_the_seam(image) -> np.ndarray:
    """The pixels either side of the seam between the halves, left of it and right of it, as rgb."""
    return np.array([image.pixelColor(x, 16).getRgb()[:3] for x in (15, 16)])


def test_the_painter_always_blends_a_picture_drawn_larger():
    """The 8 texel picture is drawn 4 times larger: as in the game's shader the pixels beside the seam are a blend."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from annotoolbox.uiedit import canvas, phoenixdraw

    for is_turned in (False, True):
        uv = uvmap.uv_map((0.0, 0.0), (1.0, 1.0), 90.0 if is_turned else 0.0, True, (8.0, 8.0))
        item = SDrawItem("image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (32.0, 32.0),
                         picture=SPictureRef("halves", "halves"), uv=uv)  # fmt: skip
        image = canvas.render(SFrame((32.0, 32.0), [item]), _Pictures(), phoenixdraw.DRAWING, background=(0, 0, 0))
        colours = {tuple(pixel) for pixel in _beside_the_seam(image).tolist()}
        assert not colours <= {(255, 0, 0), (0, 0, 255)}


def test_the_gpu_batches_carry_the_turned_part_and_the_address_mode():
    uv = uvmap.uv_map((0.0, 0.0), (1.0, 1.0), 90.0, True, (1.0, 1.0), uvmap.BORDER)
    batcher = gpubatch.CBatcher(effects)
    batcher.quad(SDrawItem("image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (32.0, 32.0), uv=uv), _quadrants())
    (found,) = batcher.m_batches
    assert found.address == uvmap.BORDER
    assert found.vertices[0, 2:4] == pytest.approx(uv.corners()[0])  # the top left corner's coordinate


def test_the_gpu_draws_what_the_painter_draws():
    moderngl = pytest.importorskip("moderngl")
    pytest.importorskip("PySide6")
    from annotoolbox.uiedit import gpucanvas, phoenixdraw

    try:
        ctx = moderngl.create_standalone_context()
    except Exception as exc:  # pattern: ok (no OpenGL driver on this machine: the test is skipped)
        pytest.skip(f"no OpenGL context: {exc}")
    backend = gpucanvas.CGpuCanvas(ctx)
    try:
        for uv in (uvmap.uv_map((0.0, 0.0), (1.0, 1.0), 90.0, True, (8.0, 8.0)),
                   uvmap.uv_map((8.0, 0.0), (1.0, 1.0), 0.0, True, (8.0, 8.0), uvmap.BORDER),
                   uvmap.uv_map((8.0, 0.0), (1.0, 1.0), 0.0, True, (8.0, 8.0), uvmap.CLAMP),
                   uvmap.uv_map((8.0, 0.0), (1.0, 1.0), 0.0, True, (8.0, 8.0), uvmap.REPEAT)):  # fmt: skip
            item = SDrawItem(
                "image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (32.0, 32.0), picture=SPictureRef("halves", "halves"), uv=uv
            )
            ui = backend.render(SFrame((32.0, 32.0), [item]), _Pictures(), (32, 32), phoenixdraw.DRAWING)
            gpu = np.array([[ui[16, x, :3] for x in (4, 28)], [ui[y, 16, :3] for y in (4, 28)]])
            painted = _drawn(uv)
            assert (gpu > 0.5).tolist() == (painted > 127).tolist()
        for is_turned in (False, True):  # the pixels beside the seam are a blend of both halves, never pure texels
            uv = uvmap.uv_map((0.0, 0.0), (1.0, 1.0), 90.0 if is_turned else 0.0, True, (8.0, 8.0))
            item = SDrawItem("image", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (32.0, 32.0),
                             picture=SPictureRef("halves", "halves"), uv=uv)  # fmt: skip
            ui = backend.render(SFrame((32.0, 32.0), [item]), _Pictures(), (32, 32), phoenixdraw.DRAWING)
            beside = ui[16, 15:17, :3]  # linear light: a blend of red and blue has both above 0.05
            assert not bool(((beside > 0.95) | (beside < 0.05)).all())
    finally:
        backend.release()
        ctx.release()
