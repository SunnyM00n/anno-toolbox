"""2070's fonts as the program measures them (guiold/fontfaces): a font table entry's face at its cell height, read
from a synthetic TrueType file (``tests.fontfiles``: a cell of 1000 units to a 1000-unit em, advances 650 and the
missing glyph's 500)."""

from __future__ import annotations

import math

import pytest
from tests import fontfiles
from tests.guiold.guioldfakes import font_install

from annotoolbox.formats import ttfread
from annotoolbox.guiold import fontfaces
from annotoolbox.guiold.fontfaces import CFace, COldMetrics, SFaceFile


def test_a_face_is_read_with_its_cell_from_the_horizontal_header_where_the_windows_metrics_are_0():
    face = fontfaces.read_face(fontfiles.truetype())
    assert (face.units_per_em, face.ascent, face.descent, face.weight) == (1000, 800, 200, 400)
    assert face.cmap[ord("H")] == 2 and face.advances[2] == 650 and face.heights == {}


def test_the_em_is_the_cell_over_the_fonts_cell_and_each_advance_is_rounded():
    face = CFace.of(fontfiles.truetype())
    assert face.at(20.0) == (20, 16, 20)  # em, ascent, line
    sized = face.sized(20.0)
    assert sized.advance("HO") == 26.0 and sized.advance("x") == 10.0  # 650 and the missing glyph's 500
    assert (sized.first, sized.ascent) == (20.0, 16.0)
    assert face.sized(30.0, is_bold=True).advance("H") == 21.0  # 19.5 up to 20, one more for the emboldening
    assert face.sized(20.0, decoration_px=2.0).first == 22.0


def test_a_face_takes_its_em_from_its_vdmx_table():
    face = CFace(SFaceFile(1000, 800, 200, 400, (500, 650), {72: 1}, {10: (8, -3), 12: (10, -3), 14: (11, -4)}))
    assert face.at(13.0) == (12, 10, 13) and face.sized(13.0).advance("H") == 8.0  # 650 at an em of 12: 7.8


def test_a_damaged_font_file_raises():
    with pytest.raises(ttfread.CTrueTypeError):
        fontfaces.read_face(b"not a font")


def test_the_font_tables_flags_and_shadow_fields_are_read(tmp_path):
    fonts = font_install(tmp_path).fonts
    assert fonts["Body"].flags == frozenset({"Relative", "TextureFont", "DefaultColor", "Antialiasing"})
    assert fonts["Head"].weight == 700 and fonts["Head"].shadow_offset is None and fonts["Head"].shadow_color is None
    lined = fonts["Lined"]
    assert (lined.shadow_offset, lined.shadow_color, lined.outline_color) == ((1.0, 2.0), -16777216, -65536)


def test_a_font_tables_style_has_its_cell_its_line_its_weight_and_only_the_shadow_its_fields_set(tmp_path):
    metrics = COldMetrics(font_install(tmp_path))
    body = metrics.style_of(metrics.font("Body"))
    assert (body.size, body.leading, body.is_bold, body.shadow, body.outline) == (20.0, 1.0, False, None, None)
    head = metrics.style_of(metrics.font("Head"))
    assert (
        head.is_bold and head.size * head.leading == 30.0 and head.shadow is None
    )  # the flag alone: no shadow, no 2 px
    lined = metrics.style_of(metrics.font("Lined"))
    assert lined.size * lined.leading == 12.0 and lined.outline == ((255, 0, 0), 1.0)
    rgb, alpha, distance, angle = lined.shadow
    assert (
        (rgb, alpha) == ((0, 0, 0), 1.0) and distance == pytest.approx(math.sqrt(5)) and angle == pytest.approx(63.4349)
    )


def test_the_metrics_measure_and_name_the_family_as_the_core_asks(tmp_path):
    metrics = COldMetrics(font_install(tmp_path))
    style = metrics.style_of(metrics.font("Body"))
    assert metrics.measure("HO HO", style, 0.0) == (65.0, 20.0)
    style.is_wrapping = True
    assert metrics.measure("HO HO", style, 30.0) == (26.0, 40.0)
    assert metrics.family("Body", "eng") == ("Test Sans", 1.0) and metrics.family("Nothing", "eng") == (None, 1.0)
    assert metrics.by_family("test") is metrics.font("Body") and metrics.by_family("Arial") is None


def test_a_relative_font_is_made_at_the_screens_scale_and_answers_in_virtual_pixels(tmp_path):
    metrics = COldMetrics(font_install(tmp_path), scale=1.5)
    assert metrics.cell(metrics.font("Body")) == 20.0 and metrics.cell(metrics.font("System")) == 14.0 / 1.5
    assert metrics.sized(metrics.font("Body"), 20.0).advance("H") == pytest.approx(20.0 / 1.5)  # 650 at an em of 30
    assert metrics.em(metrics.font("Body"), 20.0) == 20.0


def test_a_font_without_a_file_or_with_a_damaged_one_is_estimated(tmp_path):
    damaged = COldMetrics(font_install(tmp_path, font=b"not a font"))
    assert damaged.face("fonts/test.ttf") is None
    sized = damaged.sized(damaged.font("Body"), 20.0)
    assert sized.advance("ab") == pytest.approx(2 * 0.5 * 20.0 * fontfaces.ESTIMATED_EM)
    assert COldMetrics(None).font("Body") is None and COldMetrics(None).sized(None, 10.0).first > 0
