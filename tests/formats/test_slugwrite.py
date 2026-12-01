"""Glyph data files written and read back (formats/slugwrite, formats/slugread), on a synthetic TrueType font; the
shipped files of an installed 117 read by the same reader."""

import struct

import pytest
from tests import fontfiles
from tests.fakes import installed

from annotoolbox.formats import phoenix, phoenixedit, phoenixread, slugread, slugwrite, ttfread


@pytest.fixture(scope="module")
def font():
    return slugread.read(slugwrite.write(slugwrite.font_of(ttfread.read(fontfiles.truetype("Test Sans", "Bold")))))


def test_the_headers_the_keys_and_the_glyph_index_are_laid_out_as_the_shipped_files(font):
    assert font.data[:4] == b"guls" and font.version == 0x720
    assert font.words[:2] == (11, 0x70) and font.words[7:] == (0,) * 21  # no kerning, no substitutions
    assert all((slugwrite.HEADER + word) % 64 == 0 for word in (font.words[3], font.words[4], font.words[6]))
    assert list(font.keys) == ["MTRC", "TYPO", "HITE", "BBOX", "SUBS", "SUPS", "NAME", "SNAM", "UNDR", "STRK", "POLY"]
    assert font.floats("MTRC") == pytest.approx((0.8, -0.2, 0.09))
    assert font.floats("HITE") == pytest.approx((0.7, 0.5))
    assert font.floats("SUBS") == pytest.approx((0.65, 0.6, 0.0, -0.075))  # the subscript offset points down
    assert font.floats("UNDR")[:2] == pytest.approx((0.05, -0.15))  # the bottom edge: the top less the thickness
    assert (font.text("NAME"), font.text("SNAM")) == ("Test Sans", "Bold")
    assert font.curves.width == font.bands.width == 4096
    assert len(font.pages) == (0x1F600 >> 8) + 1 and font.pages[0] == 0 and font.pages[1] == -1
    # glyph 0 is the missing glyph, then one glyph per drawn glyph by its first code point; H and the emoji share one
    numbers = {code: slugread.glyph_of(font, code) for code in (0x20, 0x48, 0x4F, 0x6F, 0x1F600, 0x41)}
    assert numbers == {0x20: 1, 0x48: 2, 0x4F: 3, 0x6F: 4, 0x1F600: 2, 0x41: 0}
    assert font.glyph_count == 5


def test_a_glyph_record_carries_its_box_bands_and_advance(font):
    ring = slugread.record(font, 3)
    assert ring.box == pytest.approx((0.1, 0.0, 0.6, 0.7)) and ring.advance == pytest.approx(0.65)
    assert all(1 <= count <= slugwrite.MAX_BANDS for count in ring.counts) and ring.polygon_code == 0
    assert ring.scale == pytest.approx((ring.counts[0] / 0.5, ring.counts[1] / 0.7))
    space = slugread.record(font, 1)
    assert space.counts == (0, 0) and space.advance == pytest.approx(0.65)
    with pytest.raises(slugread.CSlugError):
        slugread.record(font, 5)


@pytest.mark.parametrize("ppem", [16, 48])
def test_the_shader_reckons_a_written_glyph_inside_out_and_its_hole_as_the_outline_has_them(font, ppem):
    ring = 3
    assert slugread.coverage(font, ring, 0.15, 0.35, ppem) == pytest.approx(1.0)  # the frame
    assert slugread.coverage(font, ring, 0.35, 0.35, ppem) == pytest.approx(0.0)  # the hole
    assert slugread.coverage(font, ring, 0.8, 0.35, ppem) == pytest.approx(0.0)  # beside it
    assert 0.2 < slugread.coverage(font, ring, 0.1, 0.35, ppem) < 0.8  # on the edge: half
    round_ = 4
    assert slugread.coverage(font, round_, 0.3, 0.3, ppem) == pytest.approx(1.0)  # the curves' middle
    assert slugread.coverage(font, round_, 0.12, 0.05, ppem) == pytest.approx(0.0)  # a corner of its box


def test_a_composite_glyph_and_the_decorations_are_drawn_like_a_glyph():
    truetype = ttfread.read(fontfiles.truetype(mapping={0x48: 2, 0xC0: fontfiles.COMPOSITE}))
    font = slugread.read(slugwrite.write(slugwrite.font_of(truetype)))
    moved = slugread.glyph_of(font, 0xC0)
    assert slugread.record(font, moved).box == pytest.approx((0.15, 0.1, 0.55, 0.8))
    assert slugread.coverage(font, moved, 0.5, 0.75, 32) == pytest.approx(1.0)
    x, y = struct.unpack_from("<2H", font.keys["STRK"], 8)
    count, _offset = font.bands.values[2 * (y * 4096 + x) : 2 * (y * 4096 + x) + 2]
    assert (x, y) == (6, 0) and count == 2  # after the underline's six texels: the two upright edges


def test_only_the_asked_code_points_are_written():
    truetype = ttfread.read(fontfiles.truetype())
    font = slugwrite.font_of(truetype, [0x48, 0x41])
    assert [glyph.code_points for glyph in font.glyphs] == [(), (0x48,)]


def test_a_font_without_glyphs_is_refused():
    with pytest.raises(ValueError):
        slugwrite.write(slugwrite.SSlugFont(()))


@pytest.mark.parametrize(
    "cut, words",
    [(0, "signature"), (90, "signature"), (-8, "texture")],
    ids=["empty", "short", "texture cut"],
)
def test_a_damaged_file_raises_the_readers_error(font, cut, words):
    with pytest.raises(slugread.CSlugError, match=words):
        slugread.read(font.data[:cut])


def test_a_file_with_two_resources_or_another_texture_format_is_refused(font):
    two = bytearray(font.data)
    struct.pack_into("<I", two, 12, 2)
    with pytest.raises(slugread.CSlugError, match="one font"):
        slugread.read(bytes(two))
    other = bytearray(font.data)
    other[0x20:0x24] = b"4TLF"
    with pytest.raises(slugread.CSlugError, match="format"):
        slugread.read(bytes(other))


def test_the_shipped_glyph_data_reads_and_draws():
    files = installed("anno117")
    if files is None:
        pytest.skip("needs an installed Anno 117 (ANNO117_DIR)")
    schema = phoenix.load_schema()
    data = phoenixread.load(files.read(phoenix.GENERATED + "dcc52423-3631-4ef8-b898-a79e80c26875"), schema)
    raw = phoenixedit.get_entry(data.m_root, "dd9db274")["raw"]
    font = slugread.read(raw[raw.find(b"guls") :])
    assert font.text("NAME") == "Lisboa Sans Pro" and font.glyph_count == 604
    letter = slugread.glyph_of(font, ord("H"))
    box = slugread.record(font, letter).box
    stem = box[0] + 0.02
    assert slugread.coverage(font, letter, stem, box[3] / 2, 32) == pytest.approx(1.0)
