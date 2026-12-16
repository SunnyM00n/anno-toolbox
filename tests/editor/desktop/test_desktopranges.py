"""The heights' range per block of the finest nodes (``editor.desktop.desktopranges``): made again only for the blocks an
edit's box reached, with the answer of the whole island's at every step."""

from __future__ import annotations

import numpy as np
import pytest

from annotoolbox.editor.desktop import desktopranges

STEP = 0.5  # tiles a sample; a block of the finest nodes is 4 tiles: 8 samples


def _box_of_samples(first_row: int, last_row: int, first_column: int, last_column: int) -> tuple:
    """The tiles box (x0, z0, x1, z1) of the samples' span."""
    return (first_column * STEP, first_row * STEP, last_column * STEP, last_row * STEP)


@pytest.mark.parametrize("side", [33, 65, 77, 20])
def test_the_blocks_made_again_equal_the_whole_islands_after_each_edit(side, monkeypatch):
    monkeypatch.setenv(desktopranges.STROKE_ENV, "1")
    rng = np.random.default_rng(side)
    base = rng.random((side, side)).astype(np.float32)
    heights = base.copy()
    ranges = desktopranges.CBlockRanges(STEP)
    ranges.set(heights, heights, base, None)
    for _ in range(40):
        row, column = rng.integers(0, side, 2)
        rows, columns = rng.integers(1, 14, 2)
        row_end, column_end = min(side - 1, row + rows), min(side - 1, column + columns)
        heights[row : row_end + 1, column : column_end + 1] += rng.normal(
            0, 1, (row_end - row + 1, column_end - column + 1)
        )
        ranges.set(heights, heights, base, _box_of_samples(row, row_end, column, column_end))
        low, high = desktopranges.block_ranges(heights, STEP, 4.0)
        assert np.array_equal(ranges.m_low, low) and np.array_equal(ranges.m_high, high)
        assert np.array_equal(ranges.m_edited, desktopranges.edited_blocks(heights, base, STEP))


def test_an_edit_back_to_the_file_clears_the_blocks_edited_flag(monkeypatch):
    monkeypatch.setenv(desktopranges.STROKE_ENV, "1")
    base = np.zeros((33, 33), np.float32)
    heights = base.copy()
    ranges = desktopranges.CBlockRanges(STEP)
    ranges.set(heights, heights, base, None)
    heights[20, 3] += 0.5
    ranges.set(heights, heights, base, _box_of_samples(20, 20, 3, 3))
    assert ranges.m_edited.sum() == 1 and ranges.m_edited[2, 0]
    heights[20, 3] = 0.0
    ranges.set(heights, heights, base, _box_of_samples(20, 20, 3, 3))
    assert not ranges.m_edited.any()


def test_without_the_switch_every_set_makes_the_whole_islands(monkeypatch):
    monkeypatch.delenv(desktopranges.STROKE_ENV, raising=False)
    base = np.zeros((33, 33), np.float32)
    heights = base.copy()
    ranges = desktopranges.CBlockRanges(STEP)
    ranges.set(heights, heights, base, None)
    heights[20, 3] += 0.5
    ranges.set(heights, heights, base, _box_of_samples(0, 0, 0, 0))  # a box that misses the edit: the whole is made
    assert ranges.m_edited[2, 0]


def test_the_island_keeps_its_ranges_between_height_edits_and_hands_the_nodes_boxes(monkeypatch):
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from annotoolbox.editor.desktop import desktopgame
    from annotoolbox.editor.editchange import SChange

    monkeypatch.setenv(desktopranges.STROKE_ENV, "1")
    base = np.zeros((33, 33), np.float32)
    session = SimpleNamespace(m_heights=base.copy(), m_base_heights=base, m_step_tiles=STEP, m_size_tiles=16.0)
    terrain = SimpleNamespace(set_heights=lambda heights, box: None, m_heights=session.m_heights, m_edited=None)
    game = object.__new__(desktopgame.CGameIsland)
    game.m_renderer, game.m_terrain = SimpleNamespace(m_session=session), terrain
    game._m_pending, game._m_heights, game._m_ranges, game._m_blocks = SChange(), False, None, None
    future = SimpleNamespace(game_heights=None)
    game._m_pending.heights = (0.0, 0.0, 16.0, 16.0)
    game._sync_heights(future)  # the first: the whole island's
    assert game._block_ranges().m_levels[0][1].max() == 0.0 and not terrain.m_edited.any()
    session.m_heights[20, 3] = 3.0
    game._m_pending.heights = (1.0, 9.5, 2.0, 10.5)
    game._sync_heights(future)  # an edit: its blocks made again
    assert terrain.m_edited[2, 0] and terrain.m_edited.sum() == 1
    assert game._block_ranges().m_levels[0][1][2, 0] == 3.0


def test_a_box_past_the_heights_changes_nothing_and_new_heights_are_made_whole(monkeypatch):
    monkeypatch.setenv(desktopranges.STROKE_ENV, "1")
    base = np.zeros((33, 33), np.float32)
    ranges = desktopranges.CBlockRanges(STEP)
    ranges.set(base, base, base, None)
    kept = ranges.m_low.copy()
    ranges.set(base + 1, base + 1, base, (100.0, 100.0, 110.0, 110.0))
    assert np.array_equal(ranges.m_low, kept)
    bigger = np.ones((65, 65), np.float32)
    ranges.set(bigger, bigger, bigger, (0.0, 0.0, 1.0, 1.0))  # another grid: all again
    assert ranges.m_low.shape == (8, 8) and ranges.m_low.min() == 1.0
