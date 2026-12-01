"""A text style's glyph data found (uiengine/glyphfaces): the font data asset's bytes read as glyph data once for the
measure and the drawing, nothing for another blob or a missing asset, the measure's rule for a language's exception,
and the shipped localized fonts of an installed 117."""

import os
from pathlib import Path

import pytest
from tests import fontfiles

from annotoolbox.formats import leb128, slugwrite, ttfread
from annotoolbox.uiengine import glyphcover, glyphfaces, textmetrics

SLUG = slugwrite.write(slugwrite.font_of(ttfread.read(fontfiles.truetype("Test Sans", "Bold"))))
STORED = leb128.encode(len(SLUG)) + SLUG  # the field as the font data asset stores it: a length, then the bytes


class FakeFontFiles:
    """``CUiFiles.root`` for font data assets: each key's root holds one unnamed field of raw bytes."""

    def __init__(self, blobs: dict[str, bytes]) -> None:
        self.m_blobs = blobs

    def root(self, key: str):
        blob = self.m_blobs.get(key)
        entry = {"field": {"name": None, "hash": textmetrics.GLYPH_DATA, "code": "ffff"}, "raw": blob}
        return {"fields": [entry]} if blob is not None else None


@pytest.fixture(autouse=True)
def _forget_faces():
    glyphfaces.reset()
    yield
    glyphfaces.reset()


@pytest.mark.parametrize(
    ("blob", "is_found"),
    [(STORED, True), (b"GFOF" + bytes(40), False), (b"\x10guls" + bytes(12), False)],
    ids=["glyph data", "another blob", "damaged"],
)
def test_a_font_data_asset_gives_glyph_data_only_when_it_holds_some(monkeypatch, blob, is_found):
    monkeypatch.setattr(glyphfaces, "descriptor", lambda _files, _font, _language: "data")
    face = glyphfaces.face(FakeFontFiles({"data": blob}), "font")
    assert (face is not None) is is_found
    if is_found:
        assert face.m_ascent == pytest.approx(0.8) and face.glyph("H") == 2
        assert isinstance(face, glyphcover.CGlyphFace) and not face.m_font.curves.values  # textures: when drawn
    assert glyphfaces.face(FakeFontFiles({"data": blob}), None) is None


def test_one_face_is_read_once_per_files_and_language(monkeypatch):
    files = FakeFontFiles({"data": STORED})
    found = {"english": textmetrics.SFontRef("font", "data"), "japanese": textmetrics.SFontRef("exception", None)}
    monkeypatch.setattr(textmetrics, "resolve", lambda _files, _guid, language: found[language])
    face = glyphfaces.face(files, "localized", "english")
    assert face is not None and face is glyphfaces.face(files, "localized", "english")
    assert glyphfaces.face(files, "localized", "japanese") is None  # an exception without data: its font file
    glyphfaces.reset()
    assert glyphfaces.face(files, "localized", "english") is not face


def test_a_localized_font_the_files_lack_has_no_glyph_data():
    assert glyphfaces.face(FakeFontFiles({}), "missing") is None


def test_the_shipped_localized_fonts_carry_glyph_data():
    folder = os.environ.get("ANNO117_DIR")
    if not folder or not Path(folder).is_dir():
        pytest.skip("needs an installed Anno 117 (ANNO117_DIR)")
    from annotoolbox.sources import gametree
    from annotoolbox.uiengine import uifiles

    files = uifiles.CUiFiles(gametree.open_game("anno117", Path(folder)))
    found = [glyphfaces.face(files, entry.key, "english") for entry in files.of_kind("LF")]
    names = {face.m_font.text("NAME") for face in found if face is not None}
    assert "Lisboa Sans Pro" in names and all(face.m_ascent > 0 for face in found if face is not None)
