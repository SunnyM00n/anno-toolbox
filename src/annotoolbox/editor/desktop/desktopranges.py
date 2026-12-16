"""The heights' range per block of the finest terrain nodes, and which blocks differ from the island file's.

``block_ranges`` and ``edited_blocks`` work out the whole island; ``CBlockRanges`` keeps both between edits and, with
``ANNO_TERRAIN_STROKE_NODES=1``, makes again only the blocks an edit's box reached (the whole island's at every frame
of a height stroke was the largest part of its node work). Entry: ``CBlockRanges.set``; ``desktopgame`` reads it.
"""

from __future__ import annotations

import os

import numpy as np

from ...render import terraindraw, terrainnodes

STROKE_ENV = "ANNO_TERRAIN_STROKE_NODES"
EDIT_LEVEL = 1e-4  # a block whose heights differ from the file's by more than this (world units) is edited


def block_ranges(heights: np.ndarray, step_tiles: float, tiles: float) -> tuple[np.ndarray, np.ndarray]:
    """The lowest and highest height per block of ``tiles`` x ``tiles`` (its far edge included), [rows, columns]."""
    per = max(1, round(tiles / step_tiles))
    counts = ((heights.shape[0] - 1 + per - 1) // per, (heights.shape[1] - 1 + per - 1) // per)
    sides = (counts[0] * per + 1, counts[1] * per + 1)  # the samples the blocks reach, the far edge's repeated past
    padded = np.pad(
        heights, ((0, max(0, sides[0] - heights.shape[0])), (0, max(0, sides[1] - heights.shape[1]))), mode="edge"
    )
    padded = padded[: sides[0], : sides[1]]

    def reduce(array: np.ndarray, reducer, axis: int) -> np.ndarray:
        """Per block along ``axis``: ``reducer`` over its ``per`` samples and the next block's first (its far edge)."""
        blocks = counts[axis]
        array = np.moveaxis(array, axis, 0)
        inner = reducer(array[: blocks * per].reshape(blocks, per, *array.shape[1:]), axis=1)
        return np.moveaxis(reducer(np.stack([inner, array[per::per][:blocks]]), axis=0), 0, axis)

    low = reduce(reduce(padded, np.min, 0), np.min, 1)
    high = reduce(reduce(padded, np.max, 0), np.max, 1)
    return low.astype(float), high.astype(float)


def edited_blocks(heights: np.ndarray, base: np.ndarray, step_tiles: float) -> np.ndarray:
    """Per block of the finest nodes whether its heights differ from the island file's (those draw from the view's
    heights: the file's pages and meshes do not hold the edit)."""
    _low, high = block_ranges(np.abs(heights - base), step_tiles, 2.0**terrainnodes.MIN_LEVEL)
    return high > EDIT_LEVEL


def _blocks_of(first: int, past: int, per: int, blocks: int) -> tuple[int, int]:
    """The blocks (first, past the last) whose samples, far edge included, hold the samples ``first`` to ``past``."""
    return max(0, (first - 1) // per), min(blocks, (past - 1) // per + 1)


class CBlockRanges:
    """The range of the heights and the edited flag of every block of the finest nodes, kept between edits."""

    def __init__(self, step_tiles: float) -> None:
        self.m_step_tiles = step_tiles
        self.m_tiles = 2.0**terrainnodes.MIN_LEVEL
        self.m_low = np.zeros((0, 0))  # empty until the first ``set``
        self.m_high = np.zeros((0, 0))
        self.m_edited = np.zeros((0, 0), bool)
        self._m_delta = np.zeros((0, 0))  # the highest |heights - base| per block: ``m_edited`` is above ``EDIT_LEVEL``

    def set(self, heights: np.ndarray, edited: np.ndarray, base: np.ndarray, box: tuple | None) -> None:
        """The ranges of ``heights`` and the blocks where ``edited`` differs from ``base``: all of them, or (with the
        switch, and a ``box`` of tiles x0, z0, x1, z1 that an earlier ``set`` has a whole answer for) the blocks the
        box reaches."""
        if box is None or self.m_low.shape != self._shape_of(heights) or os.environ.get(STROKE_ENV, "") != "1":
            self.m_low, self.m_high = block_ranges(heights, self.m_step_tiles, self.m_tiles)
            self._m_delta = block_ranges(np.abs(edited - base), self.m_step_tiles, self.m_tiles)[1]
            self.m_edited = self._m_delta > EDIT_LEVEL
            return
        per = max(1, round(self.m_tiles / self.m_step_tiles))
        first_row, past_row = terraindraw.sample_span(box[1], box[3], self.m_step_tiles, heights.shape[0])
        first_column, past_column = terraindraw.sample_span(box[0], box[2], self.m_step_tiles, heights.shape[1])
        if first_row >= past_row or first_column >= past_column:  # a box past the heights: no sample changed
            return
        row_start, row_stop = _blocks_of(first_row, past_row, per, self.m_low.shape[0])
        column_start, column_stop = _blocks_of(first_column, past_column, per, self.m_low.shape[1])
        rows = slice(row_start * per, row_stop * per + 1)
        columns = slice(column_start * per, column_stop * per + 1)
        into = (slice(row_start, row_stop), slice(column_start, column_stop))
        self.m_low[into], self.m_high[into] = block_ranges(heights[rows, columns], self.m_step_tiles, self.m_tiles)
        changed = np.abs(edited[rows, columns] - base[rows, columns])
        self._m_delta[into] = block_ranges(changed, self.m_step_tiles, self.m_tiles)[1]
        self.m_edited[into] = self._m_delta[into] > EDIT_LEVEL

    def _shape_of(self, heights: np.ndarray) -> tuple[int, int]:
        """The blocks' grid of ``heights`` (``block_ranges``'s shape)."""
        per = max(1, round(self.m_tiles / self.m_step_tiles))
        return ((heights.shape[0] - 1 + per - 1) // per, (heights.shape[1] - 1 + per - 1) // per)
