"""What the island view's game bake compares to know a slice or the ground changed: the objects themselves, never
their ids (a released texture's id is given again to the next one made)."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from annotoolbox.islands import paintlayers


@pytest.fixture
def bake_module(monkeypatch):
    pytest.importorskip("PySide6")
    from annotoolbox.render.island import desktopgamebake

    # every object "has" the same id, as a reused one does: a key that holds ids cannot tell objects apart
    monkeypatch.setattr(desktopgamebake, "id", lambda _obj: 1, raising=False)
    return desktopgamebake


def test_a_page_with_new_textures_is_not_baked_with_(bake_module):
    old = {3: (object(), object())}
    new = {3: (object(), object())}
    assert bake_module.baked_with("stored", 3, old) == bake_module.baked_with("stored", 3, old)
    assert bake_module.baked_with("stored", 3, old) != bake_module.baked_with("stored", 3, new)


def test_a_node_without_a_page_is_baked_with_none(bake_module):
    assert bake_module.baked_with("grid", None, {}) == (False, None, None)


def test_the_ground_state_changes_with_the_weights_texture(bake_module):
    def state(weights_tex):
        view = SimpleNamespace(
            m_renderer=SimpleNamespace(m_ground={"ids": (1,), "known": ()}, _m_weights_tex=weights_tex, m_textures={})
        )
        return bake_module.CIslandBake._bake_state(view, SimpleNamespace(look2070=False))

    first, second = object(), object()
    assert state(first) == state(first)
    assert state(first) != state(second)


ORDER = {3: 0, 5: 1, 7: 2, 9: 3}


def _ground(per: int, block: int, tiles: int = 40):
    """Random material maps of ``tiles`` tiles at ``per`` alpha texels a tile: three materials a block."""
    from annotoolbox.render import terrainbake

    rng = np.random.default_rng(7)
    side = tiles * per
    words = np.zeros((side // block, side // block), np.uint32)
    for slot, material in enumerate(rng.choice([3, 5, 7, 9], (3, side // block, side // block))):
        words |= material.astype(np.uint32) << np.uint32(5 * slot)
    alphas = np.zeros((side, side), np.uint32)
    for slot in range(3):
        alphas |= rng.integers(0, 32, (side, side), dtype=np.uint32) << np.uint32(5 * slot)
    return terrainbake.SGroundSource([], words, alphas, float(tiles))


def _whole_stroke(per: int, block: int, points: list) -> list:
    """The maps after each point of a stroke, each painted whole by maps of their own over the file's."""
    from annotoolbox.render.island.desktopgamebake import CPaintedMaps

    seen = []
    for count in range(1, len(points) + 1):
        ground = _ground(per, block)
        stroke = {"material": 5, "radius": 3.0, "strength": 1.0, "points": [list(point) for point in points[:count]]}
        boxes = CPaintedMaps(ground, ORDER).update([], stroke)
        seen.append((ground.ids.copy(), ground.alphas.copy(), boxes))
    return seen


def _growing_stroke(ground, points: list) -> list:
    """The maps after each point of a stroke the session grows in place, and after it is committed."""
    from annotoolbox.render.island.desktopgamebake import CPaintedMaps

    maps = CPaintedMaps(ground, ORDER)
    stroke = {"material": 5, "radius": 3.0, "strength": 1.0, "points": []}
    seen = []
    for point in points:
        stroke["points"].append(list(point))
        boxes = maps.update([], stroke)
        seen.append((ground.ids.copy(), ground.alphas.copy(), boxes))
    maps.update([stroke], None)
    seen.append((ground.ids.copy(), ground.alphas.copy(), []))
    return seen


PATH = [
    (4.0, 4.0),
    (6.5, 4.5),
    (9.0, 6.0),
    (30.0, 20.0),
    (31.0, 20.0),
    (8.5, 6.5),
    (7.0, 5.0),
    (0.5, 0.5),
    (39.5, 39.5),
]


@pytest.mark.parametrize(("per", "block"), [(4, 2), (6, 3), (8, 4)])
def test_a_stroke_painted_by_its_newest_segment_gives_the_maps_of_painting_it_whole(per, block):
    pytest.importorskip("PySide6")
    whole = _whole_stroke(per, block, PATH)
    by_segment = _growing_stroke(_ground(per, block), PATH)
    for index, (old, new) in enumerate(zip(whole, by_segment, strict=False)):
        assert np.array_equal(old[0], new[0]) and np.array_equal(old[1], new[1]), f"point {index}"


def test_a_stroke_by_its_newest_segment_reports_and_bakes_only_the_blocks_it_touched():
    pytest.importorskip("PySide6")
    path = [(4.0 + 2.5 * k, 20.0) for k in range(14)]
    whole = _whole_stroke(4, 2, path)
    by_segment = _growing_stroke(_ground(4, 2), path)
    last = len(path) - 1
    assert whole[last][2][-1][2] - whole[last][2][-1][0] > 3 * (by_segment[last][2][-1][2] - by_segment[last][2][-1][0])
    assert by_segment[last][2][-1][0] > whole[last][2][-1][0]  # not back to the stroke's first point


def test_a_stroke_whose_brush_or_early_points_changed_is_painted_whole_again():
    pytest.importorskip("PySide6")
    from annotoolbox.render.island.desktopgamebake import CPaintedMaps

    ground = _ground(4, 2)
    maps = CPaintedMaps(ground, ORDER)
    stroke = {"material": 5, "radius": 3.0, "strength": 1.0, "points": [[4.0, 4.0], [6.0, 4.0]]}
    first = maps.update([], stroke)[-1]
    stroke["points"].append([8.0, 4.0])
    grown = maps.update([], stroke)[-1]
    assert grown[0] > first[0]  # the newest segment's box alone
    stroke["radius"] = 5.0
    stroke["points"].append([10.0, 4.0])
    wider = maps.update([], stroke)[-1]
    assert wider[0] <= first[0]  # a changed brush: the whole stroke again
    stroke["points"][0] = [20.0, 20.0]
    stroke["points"].append([12.0, 4.0])
    assert maps.update([], stroke)[-1][0] <= first[0] and maps.m_live[1][0] == (20.0, 20.0)


def test_paint_map_with_a_clip_puts_back_only_the_blocks_inside_it():

    ground = _ground(4, 2)
    stroke = {"material": 5, "radius": 3.0, "strength": 1.0, "points": [[10.0, 10.0], [20.0, 10.0]]}
    whole = ground.ids.copy(), ground.alphas.copy()
    paintlayers.paint_map(whole[0], whole[1], [stroke], 4, ORDER)
    clipped = ground.ids.copy(), ground.alphas.copy()
    clip = (60, 20, 76, 60)
    changed = paintlayers.paint_map(clipped[0], clipped[1], [stroke], 4, ORDER, clip)
    assert changed and np.array_equal(clipped[1][20:60, 60:76], whole[1][20:60, 60:76])
    outside = np.ones(clipped[1].shape, bool)
    outside[20:60, 60:76] = False
    assert np.array_equal(clipped[1][outside], ground.alphas[outside])  # untouched outside the clip
