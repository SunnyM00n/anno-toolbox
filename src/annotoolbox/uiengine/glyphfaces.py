"""The glyph data a text style measures and draws with, read once per font: its localized font followed to the font
data asset of the language (``textmetrics.resolve``), and that asset's glyph data held as one face for both.

``face(files, localized_font, language)`` gives a ``glyphcover.CGlyphFace`` (the measure reads its records, the
drawing its curves, whose textures load when a glyph is first drawn), or None where the font has no glyph data (a
game without it, a distance-field font, a language exception without data): the caller measures and draws such a
text from the font file. ``reset`` forgets the faces. docs/ui/fonts.md is the chain of assets,
docs/formats/slug-font-format.md the data.
"""

from __future__ import annotations

import weakref

from . import textmetrics
from .glyphcover import CGlyphFace

_g_faces: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # files -> {(font, language): CGlyphFace | None}


def face(files, localized_font: str | None, language: str = "english") -> CGlyphFace | None:
    """The glyph data a localized font (its GUID) measures and draws the language with, read once per files; None
    where it has none."""
    if not localized_font:
        return None
    known = _g_faces.setdefault(files, {})
    key = (localized_font, language)
    if key not in known:
        known[key] = _read(files, descriptor(files, localized_font, language))
    return known[key]


def descriptor(files, localized_font: str, language: str = "english") -> str | None:
    """The font data asset of a localized font in the language, as the measure finds it."""
    ref = textmetrics.resolve(files, localized_font, language)
    return ref.data if ref is not None else None


def _read(files, key: str | None) -> CGlyphFace | None:
    font = textmetrics.glyph_file(files, key)
    return CGlyphFace(font) if font is not None else None


def reset() -> None:
    """Forget every read glyph data (a changed install, the tests)."""
    _g_faces.clear()
