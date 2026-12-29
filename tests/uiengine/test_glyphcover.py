"""Glyphs drawn from their curves (uiengine/glyphcover) on a synthetic font: the grid evaluation is the text shader's
point rule, a line stands by the advances and kerning it is measured with, and an outline grows a run."""

import numpy as np
import pytest
from tests import fontfiles
from tests.uiengine import uienginefakes

from annotoolbox.formats import slugread, slugwrite, ttfread
from annotoolbox.uicore import linebreak
from annotoolbox.uiengine import glyphcover


@pytest.fixture(scope="module")
def face():
    data = slugwrite.write(slugwrite.font_of(ttfread.read(fontfiles.truetype("Test Sans", "Bold"))))
    return glyphcover.CGlyphFace(slugread.read(data))


@pytest.mark.parametrize("pixels_per_em", [12.0, 40.0])
def test_the_grid_gives_what_the_shader_gives_at_each_point(face, pixels_per_em):
    ring = face.glyph("O")  # a glyph with a hole: both rays and both crossings count
    x0, y0, x1, y1 = slugread.record(face.m_font, ring).box
    xs, ys = np.meshgrid(np.linspace(x0 - 0.05, x1 + 0.05, 23), np.linspace(y0 - 0.05, y1 + 0.05, 19))
    grid = glyphcover.cover(
        face, ring, xs.ravel().astype(np.float32), ys.ravel().astype(np.float32), (pixels_per_em, pixels_per_em)
    )
    points = [
        slugread.coverage(face.m_font, ring, float(x), float(y), pixels_per_em)
        for x, y in zip(xs.ravel(), ys.ravel(), strict=True)
    ]
    assert grid == pytest.approx(np.array(points), abs=2e-3)
    assert grid.max() == pytest.approx(1.0) and grid.min() == pytest.approx(0.0)


def test_a_line_stands_by_its_advances_from_its_baseline(face):
    pixels_per_em = 20.0
    found = glyphcover.run(face, "HO", (pixels_per_em, pixels_per_em), (10.0, 30.0))
    record_h = slugread.record(face.m_font, face.glyph("H"))
    assert found.left == int(np.floor(10.0 + record_h.box[0] * pixels_per_em))
    assert found.top + found.cover.shape[0] >= 30  # the glyphs sit on the baseline
    assert face.advance_em("HO") == pytest.approx(record_h.advance + 0.65)
    covered = np.nonzero(found.cover.max(axis=0) > 0.5)[0] + found.left
    assert covered.max() > 10.0 + record_h.advance * pixels_per_em  # the O stands after the H's advance


def test_a_line_is_drawn_with_the_glyphs_and_kerning_it_was_measured_with():
    """The measure's run (textmetrics): a soft hyphen takes no room and a kerning pair moves the glyph after it."""
    data = slugwrite.write(slugwrite.font_of(ttfread.read(fontfiles.truetype("Test Sans", "Bold"))))
    plain = glyphcover.CGlyphFace(slugread.read(data))
    grid = (20.0, 20.0)
    hyphened = glyphcover.run(plain, f"H{linebreak.SOFT_HYPHEN}O", grid, (10.0, 30.0))
    assert np.array_equal(hyphened.cover, glyphcover.run(plain, "HO", grid, (10.0, 30.0)).cover)
    kerned = glyphcover.CGlyphFace(slugread.read(uienginefakes.kerned(data, "H", "O", -0.25)))
    closer = glyphcover.run(kerned, "HO", grid, (10.0, 30.0))
    assert closer.cover.shape[1] == glyphcover.run(plain, "HO", grid, (10.0, 30.0)).cover.shape[1] - 5
    assert kerned.advance_em("HO") == pytest.approx(plain.advance_em("HO") - 0.25)


def test_a_face_read_for_the_measure_draws_the_same_line(face):
    """The measure reads no textures; the face reads them from the file's own bytes when it first draws."""
    measured = glyphcover.CGlyphFace(slugread.read(face.m_font.data, has_textures=False))
    assert not measured.m_font.curves.values
    found = glyphcover.run(measured, "HO", (20.0, 20.0), (10.0, 30.0))
    assert np.array_equal(found.cover, glyphcover.run(face, "HO", (20.0, 20.0), (10.0, 30.0)).cover)
    assert slugread.with_textures(face.m_font) is face.m_font  # a file read whole is kept as it is


def test_a_line_without_drawn_glyphs_gives_none(face):
    assert glyphcover.run(face, "  ", (20.0, 20.0), (0.0, 0.0)) is None


def test_an_outline_grows_a_run_on_every_side():
    found = glyphcover.SRun(np.pad(np.ones((2, 2), np.float32), 1), 5, 7)
    grown = glyphcover.dilate(found, 1.0)
    assert (grown.left, grown.top) == (4, 6) and grown.cover.shape == (6, 6)
    assert grown.cover[1, 2] == 1.0 and grown.cover[1, 1] == 0.0  # the disc: not the corner diagonal
    assert glyphcover.dilate(found, 0.0) is found
