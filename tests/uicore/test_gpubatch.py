"""The GPU batches of synthetic draw items: two triangles per quad in the reference space, the tint in linear light
and premultiplied, nine-slice parts, the masks as clip records, and the batches joined only with the one before."""

from __future__ import annotations

import numpy as np
import pytest
from tests.uicore.uicorefakes import FakeEffects

from annotoolbox.uicore import gpubatch, uvmap
from annotoolbox.uicore.drawlist import EBlend, SClip, SDrawItem, SPictureRef
from annotoolbox.uicore.picturedecode import SPicture

WHITE = SPicture("white", np.full((4, 4, 4), 255, np.uint8))
OTHER = SPicture("other", np.full((4, 4, 4), 128, np.uint8))


def _item(x: float = 0.0, color=(255, 255, 255), alpha: float = 1.0, **more) -> SDrawItem:
    return SDrawItem("image", (2.0, 0.0, 0.0, 2.0, x, 10.0), (50.0, 20.0), color, alpha, **more)


def test_a_quad_is_two_triangles_with_a_linear_premultiplied_tint():
    batcher = gpubatch.CBatcher(FakeEffects())
    batcher.quad(_item(color=(255, 128, 0), alpha=0.5), WHITE)
    (found,) = batcher.m_batches
    vertices = found.vertices
    assert vertices.shape == (6, gpubatch.FLOATS)
    assert tuple(vertices[2, :2]) == (100.0, 50.0) and tuple(vertices[2, 2:4]) == (1.0, 1.0)
    assert vertices[0, 4:] == pytest.approx((0.5, 0.2158605 * 0.5, 0.0, 0.5), abs=1e-5)


def test_batches_join_only_the_one_before():
    batcher = gpubatch.CBatcher(FakeEffects())
    for picture in (WHITE, WHITE, OTHER, WHITE):
        batcher.quad(_item(), picture)
    assert [len(found.parts) for found in batcher.m_batches] == [2, 1, 1]
    batcher.quad(_item(blend=EBlend.ADD), WHITE)
    batcher.quad(_item(blend=EBlend.NONE), WHITE)  # writes nothing
    assert [found.blend for found in batcher.m_batches] == [0, 0, 0, EBlend.ADD]


def test_a_nine_slice_keeps_its_border_on_screen():
    batcher = gpubatch.CBatcher(FakeEffects())
    item = _item(nine=(0.1, 0.25, 0.1, 0.25))
    batcher.quad(item, WHITE)
    parts = uvmap.parts(item.size, item.matrix, item.nine, item.uv)
    assert len(parts) == 9 and len(batcher.m_batches[0].vertices) == 9 * 6
    (rect, uv), *_ = parts
    assert rect == pytest.approx((0.0, 0.0, 2.5, 2.5)) and uv == pytest.approx((0.1, 0, 0, 0.25, 0, 0))  # 5 and 5


def test_masks_become_clip_records_and_soft_ones_come_from_the_layer():
    hard = SClip((1.0, 0.0, 0.0, 1.0, 10.0, 0.0), (30.0, 30.0))
    soft = SClip((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (64.0, 64.0), SPictureRef("mask", "mask"), soft={"AlphaThreshold": 0.2,
                 "AlphaGradient": 0.1, "InverseThreshold": True, "ExclusiveMask": True})  # fmt: skip
    batcher = gpubatch.CBatcher(FakeEffects())
    item = _item(clips=[hard, soft])
    batcher.layered(item, [(soft, WHITE)], lambda target: target.quad(item, WHITE))
    batcher.text(SDrawItem("text", item.matrix, item.size, text="Hello", clips=[hard]))
    quads, text = batcher.m_batches
    first, second = quads.clips
    assert first.inverse == (1.0, 0.0, 0.0, 1.0, -10.0, 0.0) and not first.is_soft
    assert second.is_soft and second.is_exclusive and second.step == FakeEffects.SOFT_ENDS  # the engine's step
    assert text.kind == "text" and len(text.clips) == 1 and text.item.text == "Hello"


def test_an_outline_is_four_edges():
    batcher = gpubatch.CBatcher(FakeEffects())
    batcher.outline((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (10.0, 10.0), (0, 255, 0), 2.0)
    vertices = batcher.m_batches[0].vertices
    assert len(vertices) == 24
    assert vertices[:, 0].min() == pytest.approx(-1.0) and vertices[:, 0].max() == pytest.approx(11.0)
