"""2070's font sizes (uicore/fontcell): a cell height's em, from a ``VDMX`` table or from the font's cell."""

from __future__ import annotations

import struct

import pytest
from tests import fontfiles

from annotoolbox.formats import ttfread
from annotoolbox.uicore import fontcell


def _vdmx(rows: list[tuple[int, int, int]]) -> bytes:
    """A ``VDMX`` table of one group for every ratio: (em, top, bottom) per row."""
    group = struct.pack(">HBB", len(rows), 8, 255) + b"".join(struct.pack(">Hhh", *row) for row in rows)
    return struct.pack(">HHH", 0, 1, 1) + struct.pack(">BBBB", 0, 0, 0, 0) + struct.pack(">H", 12) + group


def test_a_fonts_cell_is_read_from_the_horizontal_header_where_the_windows_metrics_are_0():
    assert fontcell.read(fontfiles.truetype()) == fontcell.SCellFace(1000, 800, 200, {})


def test_a_fonts_weight_class_is_read_and_one_that_states_none_is_normal():
    data = bytearray(fontfiles.truetype())
    assert fontcell.read(bytes(data)).weight == fontcell.NORMAL_WEIGHT  # the stand-in's weight class is 0
    os2_offset = struct.unpack_from(">I", data, data.index(b"OS/2") + 8)[0]  # the table directory's record
    struct.pack_into(">H", data, os2_offset + 4, 700)
    assert fontcell.read(bytes(data)).weight == 700


def test_a_vdmx_table_gives_the_largest_em_whose_glyphs_fit_the_cell():
    heights = fontcell.read_heights(_vdmx([(10, 8, -3), (12, 10, -3), (14, 11, -4)]))
    assert heights == {10: (8, -3), 12: (10, -3), 14: (11, -4)}
    face = fontcell.SCellFace(1000, 800, 200, heights)
    assert fontcell.at(face, 13.0) == (12, 10, 13)
    assert fontcell.at(face, 40.0)[0] == 40  # past the table: the cell rule


def test_the_tables_top_row_and_the_gaps_of_a_sparse_table_are_the_tables():
    """A cell the tallest row fits exactly was given the cell rule (em 15) instead of that row's em."""
    face = fontcell.SCellFace(1000, 800, 200, {10: (8, -3), 14: (11, -4), 30: (24, -9)})
    assert fontcell.at(face, 33.0) == (30, 24, 33)  # the top row
    assert fontcell.at(face, 20.0) == (14, 11, 15)  # between two rows far apart: the largest that fits
    assert fontcell.at(face, 34.0)[0] == 34  # past the tallest row: the cell rule
    assert fontcell.at(face, 9.0)[0] == 9  # below the first row too


# MagistralTT's rows around its first four ties, em: (top, bottom), as the font file has their heights
_TIES = {
    10: (12, -4), 11: (13, -4), 12: (13, -4), 13: (15, -5),
    15: (17, -6), 16: (17, -6), 23: (26, -9), 24: (26, -9), 25: (27, -9),
    26: (29, -10), 27: (30, -10), 28: (30, -10),
}  # fmt: skip


@pytest.mark.parametrize(("cell", "em"), [(17, 11), (23, 15), (35, 23), (40, 27)])
def test_of_two_ems_as_high_as_the_cell_the_smaller_is_taken(cell, em):
    """Windows' choice for MagistralTT (asked on 2026-12-05); the larger em was taken."""
    face = fontcell.SCellFace(1000, 1009, 200, _TIES)
    top, bottom = _TIES[em]
    assert fontcell.at(face, cell) == (em, top, cell)


@pytest.mark.parametrize(("cell", "em"), [(16, 10), (18, 12), (20, 13), (24, 16), (36, 25), (39, 26)])
def test_a_cell_that_is_not_a_ties_height_takes_the_largest_em_that_fits(cell, em):
    """Above a tie's height the larger of the two stays (18 takes 12, 24 takes 16), as Windows does."""
    assert fontcell.at(fontcell.SCellFace(1000, 1009, 200, _TIES), cell)[0] == em


@pytest.mark.parametrize(("size", "em"), [(28, 19), (26, 17), (44, 30)])
def test_magistrals_table_size_is_a_smaller_em_than_its_cell_gives(size, em):
    """The three pairs of docs/ui/fonts.md, over the font file's rows around them."""
    heights = {17: (19, -6), 18: (20, -7), 19: (21, -7), 20: (22, -8), 29: (32, -11), 30: (33, -11)}
    face = fontcell.SCellFace(1000, 1009, 200, heights)
    assert fontcell.at(face, size)[0] == em


def test_dejavu_has_no_table_so_its_cell_gives_the_em():
    assert fontcell.at(fontcell.SCellFace(2048, 1901, 483), 14)[0] == 12


def test_a_damaged_or_missing_vdmx_table_gives_no_heights_and_a_damaged_font_file_raises():
    assert fontcell.read_heights(b"") == {} and fontcell.read_heights(_vdmx([(10, 8, -3)])[:14]) == {}
    for data in (b"", b"not a font", fontfiles.truetype()[:40]):
        with pytest.raises(ttfread.CTrueTypeError):
            fontcell.read(data)
