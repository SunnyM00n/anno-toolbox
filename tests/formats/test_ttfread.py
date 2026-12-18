"""TrueType fonts read (formats/ttfread): the character map, the metrics, the contours and their segments."""

import struct

import pytest
from tests import fontfiles

from annotoolbox.formats import ttfread


def test_the_character_map_metrics_and_names_are_read():
    font = ttfread.read(fontfiles.truetype("Test Sans", "Bold"))
    assert font.units_per_em == 1000 and font.glyph_count == 6
    assert font.cmap == fontfiles.CMAP  # both subtables, the code point beyond the BMP too
    assert font.advances == [500] + [fontfiles.ADVANCE] * 5
    assert font.hhea == (800, -200, 90) and font.typo == (750, -250, 200)
    assert (font.cap_height, font.x_height) == (700, 500)
    assert font.underline == (50, -100) and font.strikeout == (50, 300)
    assert font.subscript == (650, 600, 0, 75) and font.superscript == (650, 600, 0, 350)
    assert (font.family, font.subfamily) == ("Test Sans", "Bold")


def test_a_glyphs_contours_and_a_composites_moved_parts():
    font = ttfread.read(fontfiles.truetype())
    assert ttfread.contours(font, 3) == [[(float(x), float(y), on) for x, y, on in c] for c in fontfiles.RING]
    assert ttfread.contours(font, 1) == []  # the space
    moved = ttfread.contours(font, fontfiles.COMPOSITE)
    assert moved == [[(x + 50.0, y + 100.0, on) for x, y, on in fontfiles.BOX[0]]]


def test_segments_close_the_contour_and_put_an_on_point_between_two_off_points():
    box = ttfread.quadratics([(0.0, 0.0, True), (0.0, 10.0, True), (10.0, 10.0, True)])
    assert box == [((0.0, 0.0), None, (0.0, 10.0)), ((0.0, 10.0), None, (10.0, 10.0)), ((10.0, 10.0), None, (0.0, 0.0))]
    font = ttfread.read(fontfiles.truetype())
    round_ = ttfread.quadratics(ttfread.contours(font, 4)[0])
    assert len(round_) == 4 and all(control is not None for _start, control, _end in round_)
    assert round_[0][0] == (200.0, 150.0)  # the midpoint of the last and the first off point starts it
    assert round_[-1][2] == round_[0][0]  # closed
    assert ttfread.quadratics([(1.0, 1.0, True)]) == []


@pytest.mark.parametrize(
    "data, words",
    [
        (b"", "not a TrueType"),
        (b"OTTO" + bytes(40), "CFF"),
        (fontfiles.truetype()[:60], "cut short"),
        (fontfiles.truetype()[:400], "past the end"),
    ],
    ids=["empty", "cff", "directory cut", "table cut"],
)
def test_a_file_that_is_no_truetype_font_raises_the_readers_error(data, words):
    with pytest.raises(ttfread.CTrueTypeError, match=words):
        ttfread.read(data)


def test_a_missing_table_and_a_damaged_glyph_raise_the_readers_error():
    data = bytearray(fontfiles.truetype())
    count = struct.unpack_from(">H", data, 4)[0]
    for i in range(count):  # rename the head table: it is then missing
        if data[12 + 16 * i : 16 + 16 * i] == b"head":
            data[12 + 16 * i : 16 + 16 * i] = b"xxxx"
    with pytest.raises(ttfread.CTrueTypeError, match="head"):
        ttfread.read(bytes(data))
    data = bytearray(fontfiles.truetype())
    for i in range(count):  # a character map whose first subtable claims more segments than it holds
        if data[12 + 16 * i : 16 + 16 * i] == b"cmap":
            cmap = struct.unpack_from(">I", data, 20 + 16 * i)[0]
            struct.pack_into(">H", data, cmap + struct.unpack_from(">I", data, cmap + 8)[0] + 6, 0xFFFE)
    with pytest.raises(ttfread.CTrueTypeError, match="cmap"):
        ttfread.read(bytes(data))
    font = ttfread.read(fontfiles.truetype())
    font.glyf = font.glyf[:12]
    with pytest.raises(ttfread.CTrueTypeError, match="glyph 3"):
        ttfread.contours(font, 3)
    with pytest.raises(ttfread.CTrueTypeError, match="glyph 99"):
        ttfread.contours(font, 99)


def _cmap(*subtables: bytes) -> bytes:
    """A character map whose Windows (3, 1) records point at ``subtables`` in order."""
    records, body, at = b"", b"", 4 + 8 * len(subtables)
    for sub in subtables:
        records += struct.pack(">HHI", 3, 1, at + len(body))
        body += sub
    return struct.pack(">HH", 0, len(subtables)) + records + body


def test_the_byte_trimmed_and_many_to_one_subtables_map_their_code_points():
    byte = struct.pack(">HHH", 0, 262, 0) + bytes([0] * 65 + [7] + [0] * 190)  # format 0: "A" -> glyph 7
    trimmed = struct.pack(">HHHHH", 6, 16, 0, 0x30, 3) + struct.pack(">HHH", 4, 0, 6)  # "0" -> 4, "2" -> 6
    many = struct.pack(">HHIII", 13, 0, 28, 0, 1) + struct.pack(">III", 0x4E00, 0x4E02, 9)  # three CJK -> glyph 9
    assert ttfread.character_map(_cmap(byte, trimmed, many)) == {
        0x41: 7,
        0x30: 4,
        0x32: 6,
        0x4E00: 9,
        0x4E01: 9,
        0x4E02: 9,
    }
    assert ttfread.character_map(_cmap(many), glyph_count=9) == {}  # a glyph past the font's last is dropped
    with pytest.raises(ttfread.CTrueTypeError, match="cmap"):
        ttfread.character_map(_cmap(struct.pack(">HHH", 0, 262, 0) + bytes(10)))  # format 0 cut short


def test_a_group_count_that_does_not_fit_the_table_is_the_readers_error():
    groups = struct.pack(">HHIII", 12, 0, 16, 0, 0xFFFFFFFF) + struct.pack(">III", 0x41, 0x41, 7)
    with pytest.raises(ttfread.CTrueTypeError, match="past the end"):
        ttfread.character_map(_cmap(groups))


def test_overlapping_groups_that_map_far_more_than_unicode_has_are_refused_at_once():
    many = 20  # each group covers every code point: 20 x 0x110000 loop turns without the budget
    groups = struct.pack(">HHIII", 12, 0, 16 + 12 * many, 0, many) + struct.pack(">III", 0, 0x10FFFF, 1) * many
    with pytest.raises(ttfread.CTrueTypeError, match="more codes"):
        ttfread.character_map(_cmap(groups))
    segments = 40  # format 4: every segment covers 0..0xFFFE, 40 x 65,535 turns
    format4 = struct.pack(">HHHHHHH", 4, 0, 0, 2 * segments, 0, 0, 0) + struct.pack(">H", 0xFFFE) * segments + bytes(2)
    format4 += bytes(2 * segments) * 3  # starts, deltas, ranges
    with pytest.raises(ttfread.CTrueTypeError, match="more codes"):
        ttfread.character_map(_cmap(format4))


def test_a_subtable_that_several_records_share_is_read_and_charged_once():
    whole = struct.pack(">HHIII", 13, 0, 28, 0, 1) + struct.pack(">III", 0, 0x10FFFF, 5)  # every code point -> glyph 5
    records = b"".join(struct.pack(">HHI", platform, 1, 28) for platform in (0, 3, 0))  # three records, one subtable
    shared = struct.pack(">HH", 0, 3) + records + whole
    found = ttfread.character_map(shared)  # charged three times it would pass the budget of two full maps
    assert len(found) == 0x110000 and found[0x41] == 5


def test_a_table_is_found_in_a_lone_font_and_in_each_font_of_a_collection():
    data = fontfiles.truetype()
    assert ttfread.collection(data) == (0,)
    assert ttfread.character_map(ttfread.table(data, b"cmap")) == fontfiles.CMAP
    assert ttfread.table(data, b"CFF ") == b""
    head = struct.pack(">4sHHI", b"ttcf", 1, 0, 2) + struct.pack(">II", 20, 40)
    assert ttfread.collection(head) == (20, 40)
    with pytest.raises(ttfread.CTrueTypeError, match="directory"):
        ttfread.table(b"junk", b"cmap")
