"""The ground of a built island (islands/islandground.py): the layers laid over each other, the painted strokes, the
opacities the game composites back and the beach."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from annotoolbox.islands import islandground


def test_layer_opacities_composite_back_to_the_weights_in_id_order():
    """Laid one over another in the material set's order (by ID, the lowest first and opaque), the
    encoded opacities give back each material's weight, whatever the slot order."""
    rng = np.random.default_rng(3)
    w = rng.random((4, 5, 5))
    w[3, :2] = 0  # a slot unused on some texels
    ids = np.stack([np.full((5, 5), m) for m in (12, 3, 20, 7)])
    ids[3, :2] = -1
    w /= w.sum(axis=0)
    op = islandground.layer_opacities(w, ids)
    for t in np.ndindex(5, 5):
        got = np.zeros(4)
        for s in np.argsort(ids[(slice(None), *t)]):  # composite in ID order, the lowest first
            if ids[(s, *t)] < 0:
                continue
            got *= 1 - op[(s, *t)]
            got[s] = op[(s, *t)]
        assert np.allclose(got, w[(slice(None), *t)])


def test_beach_on_gentle_shores_only():
    """The beach byte: full where a gentle shore meets the sea, on both sides of the waterline,
    nothing at a cliff or far out at sea."""
    x = np.arange(40, dtype=float)
    gentle = np.tile(1.0 - 0.1 * x, (20, 1))  # 0.1 a tile down into the sea
    cliff = np.tile(np.where(x < 20, 2.0, -3.0), (20, 1))
    b = islandground.beach_map(gentle, 1.0)
    assert b[10, 9] == 255 and b[10, 12] == 255  # either side of the waterline (x = 10)
    assert b[10, 30] == 0  # far out
    assert islandground.beach_map(cliff, 1.0)[10, 19:22].max() == 0


def test_blend_alpha_inverts_the_games_material_blend():
    """Written through blend_alpha, the game's smoothstep(sat(s * (a - 1) + (s + 1) * alpha)) gives
    back the opacity wanted at the texture's mean alpha; the opaque base stays opaque."""
    want = np.array([0.0, 0.1, 0.3, 0.5, 0.8, 1.0])
    for s, a in ((0.8, 1.0), (2.3, 0.7), (0.4, 0.9)):
        alpha = islandground.blend_alpha(want, s, a)
        x = np.clip(s * (a - 1) + (s + 1) * alpha, 0, 1)
        got = x * x * (3 - 2 * x)
        assert np.allclose(got[1:-1], want[1:-1], atol=1e-6) and alpha[0] == 0 and alpha[-1] == 1


def _chunked_island(layers_of_chunks):
    """An island of 2 x 1 chunks of 4 tiles; each chunk lists its (texture GUID, 3 x 3 alpha grid) layers."""
    chunks = [(i, 0, 4, layers) for i, layers in enumerate(layers_of_chunks)]
    return SimpleNamespace(texture_chunks=lambda: iter(chunks))


def _full(value: int = 255):
    return [[value] * 3 for _ in range(3)]


def _builder(layers_of_chunks):
    return SimpleNamespace(
        size=8, pad_x=0, pad_z=0, paint_curves={}, report={}, island=_chunked_island(layers_of_chunks)
    )


def test_each_chunk_is_composited_by_its_own_layer_order():
    """Two chunks that order the same textures the other way round: the top layer of each takes its texels."""
    builder = _builder([[(0, _full()), (7, _full()), (9, _full())], [(0, _full()), (9, _full()), (7, _full())]])
    index = {3: 0, 5: 1}
    weights, remaining = islandground.CGroundMixin._composite_chunks(builder, 1, {7: 3, 9: 5}, index)
    assert weights[1, 0, 0] > 0.99 and weights[0, 0, 0] < 0.01  # left chunk: 9 is on top, it is material 5
    assert weights[0, 0, 7] > 0.99 and weights[1, 0, 7] < 0.01  # right chunk: 7 is on top, it is material 3
    assert builder.report == {}


def test_a_ground_texture_outside_the_set_is_counted_where_its_layer_is_left_out():
    builder = _builder([[(0, _full()), (88, _full()), (7, _full(120))], [(0, _full()), (88, _full())]])
    weights, remaining = islandground.CGroundMixin._composite_chunks(builder, 1, {7: 3}, {3: 0})
    # the dummy texture (88) of both chunks is 4 x 4 texels each; the layer below shows, here the sea bed
    assert builder.report["ground layers outside the set (texels)"] == {"texture 88": 2 * 4 * 4}
    assert remaining[0, 7] > 0.99 and weights[0, 0, 7] == 0


def test_a_painted_stroke_of_a_material_outside_the_set_is_in_the_report_too():
    weights = np.ones((1, 8, 8), np.float32)
    stroke = {"material": 99, "radius": 1, "points": [[2, 2]]}
    report: dict = {}
    with pytest.warns(RuntimeWarning, match="match nothing"):
        islandground.paint_strokes(weights, [3], [stroke], 1, report)
    assert report == {"painted strokes outside the ground's set": [99]}
