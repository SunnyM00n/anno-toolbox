"""117's glyph data files read: the headers, the keys, a code point's glyph and its record, the two textures.

``read(data)`` gives an ``SSlugFile`` (``CSlugError`` for anything else); ``glyph_of(font, code_point)`` and
``record(font, number)`` find a glyph, ``kerning(font, number)`` the pairs that end in it, ``ligatures`` and
``substitutions`` its ligatures and other forms;
``coverage(font, number, x, y, pixels_per_em)`` evaluates it at a point as the game's text shader does. The format
is docs/formats/slug-font-format.md; ``slugwrite`` writes it.
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass

from .errors import CFormatError
from .slugwrite import BAND_FORMAT, CURVE_FORMAT, FONT_HEADER, GLYPH_RECORD, HEADER

_SIGNATURE = b"guls"
MAX_KEYS = 64  # the shipped files have 11 to 14


class CSlugError(CFormatError):
    """Not a glyph data file, or a damaged one."""


@dataclass(frozen=True)
class STexture:
    """One texture: its size in texels and its values (four floats a texel, or two integers)."""

    width: int
    height: int
    values: tuple


@dataclass(frozen=True)
class SGlyphRecord:
    """The fields of a glyph record the shader and the layout read (em)."""

    box: tuple[float, float, float, float]
    location: tuple[int, int]
    counts: tuple[int, int]  # vertical, horizontal bands
    scale: tuple[float, float]
    polygon_code: int
    advance: float


@dataclass(frozen=True)
class SSlugFile:
    """A read glyph data file: the version, the font header's words, the keys' data by code, the textures."""

    data: bytes
    version: int
    words: tuple[int, ...]
    keys: dict[str, bytes]
    pages: tuple[int, ...]
    curves: STexture
    bands: STexture

    @property
    def glyph_count(self) -> int:
        return self.words[5]

    def floats(self, key: str) -> tuple[float, ...]:
        """A key's data as floats (``MTRC``, ``HITE``, ``BBOX`` ...)."""
        raw = self.keys.get(key, b"")
        return struct.unpack(f"<{len(raw) // 4}f", raw[: len(raw) // 4 * 4])  # pattern: ok (length checked)

    def text(self, key: str) -> str:
        """A key's data as text (``NAME``, ``SNAM``)."""
        return self.keys.get(key, b"").split(b"\0", 1)[0].decode("utf-8", "replace")


def _texture(data: bytes, at: int, kind: bytes, should_include_values: bool = True) -> STexture:
    fields = struct.unpack_from("<4s2i2Ii", data, at)  # pattern: ok (length checked)
    tag, width, height, compression, _size, offset = fields
    if tag != kind or compression:
        raise CSlugError(f"texture format {tag!r} or compression {compression} is not read")
    texel = 8 if kind == CURVE_FORMAT else 4
    if width <= 0 or height <= 0 or offset < 0 or offset + width * height * texel > len(data):
        raise CSlugError("a texture lies past the end of the file")
    if not should_include_values:
        return STexture(width, height, ())
    code = "e" if kind == CURVE_FORMAT else "H"
    count = width * height * (4 if kind == CURVE_FORMAT else 2)
    return STexture(width, height, struct.unpack_from(f"<{count}{code}", data, offset))


def read(data: bytes, has_textures: bool = True) -> SSlugFile:
    """A ``.slug`` file (the bytes of a font data asset's field); ``has_textures=False`` leaves the two textures' values
    unread (a measure needs the records alone, and an Asian face's textures run to millions of values)."""
    if len(data) < HEADER + FONT_HEADER or data[:4] != _SIGNATURE:
        raise CSlugError("not a glyph data file (no 'slug' signature, or shorter than its headers)")
    version, kind, count = struct.unpack_from("<3I", data, 4)  # pattern: ok (length checked)
    if kind != 0 or count != 1:
        raise CSlugError(f"resource type {kind}, count {count}: only one font is read")
    curves, bands = _texture(data, 0x20, CURVE_FORMAT, has_textures), _texture(data, 0x38, BAND_FORMAT, has_textures)
    words = struct.unpack_from("<28i", data, HEADER)
    if not 0 <= words[0] <= MAX_KEYS or not 0 <= words[2] <= 0x1100:  # the keys and the pages of all of Unicode
        raise CSlugError(f"{words[0]} keys or {words[2]} pages: not a font header")
    try:
        entries = [struct.unpack_from("<4sI", data, HEADER + words[1] + 8 * k) for k in range(words[0])]
        starts = [HEADER + words[1] + 8 * k + offset for k, (_tag, offset) in enumerate(entries)]
        ends = [*starts[1:], HEADER + words[3]]  # the last key's data ends at the page index, padded
        keys = {
            tag[::-1].decode("latin-1"): data[start:end]
            for (tag, _), start, end in zip(entries, starts, ends, strict=True)
        }
        pages = struct.unpack_from(f"<{words[2]}h", data, HEADER + words[3])
    except struct.error as error:
        raise CSlugError(f"the key table or the page index is cut short: {error}") from error
    if HEADER + words[6] + GLYPH_RECORD * words[5] > len(data):
        raise CSlugError("the glyph records lie past the end of the file")
    return SSlugFile(data, version, words, keys, pages, curves, bands)


def with_textures(font: SSlugFile) -> SSlugFile:
    """``font`` with its two textures' values, read from its own bytes where ``read`` left them out (the measure's
    file, drawn later)."""
    if font.curves.values or not font.curves.width:
        return font
    curves, bands = _texture(font.data, 0x20, CURVE_FORMAT), _texture(font.data, 0x38, BAND_FORMAT)
    return SSlugFile(font.data, font.version, font.words, font.keys, font.pages, curves, bands)


def glyph_of(font: SSlugFile, code_point: int) -> int:
    """The glyph number of a code point; 0, the missing glyph, when the font lacks it."""
    page = code_point >> 8
    if page >= len(font.pages) or font.pages[page] < 0:
        return 0
    at = HEADER + font.words[4] + 4 * (font.pages[page] * 256 + (code_point & 255))
    return struct.unpack_from("<i", font.data, at)[0] if at + 4 <= len(font.data) else 0  # pattern: ok (length checked)


def record(font: SSlugFile, number: int) -> SGlyphRecord:
    """Glyph ``number``'s record."""
    if not 0 <= number < font.glyph_count:
        raise CSlugError(f"glyph {number} is not in the font")
    at = HEADER + font.words[6] + GLYPH_RECORD * number
    box = struct.unpack_from("<4f", font.data, at)  # pattern: ok (length checked)
    location, counts = struct.unpack_from("<2H", font.data, at + 16), struct.unpack_from("<2h", font.data, at + 20)
    scale = struct.unpack_from("<2f", font.data, at + 24)
    polygon_code = struct.unpack_from("<H", font.data, at + 34)[0]
    return SGlyphRecord(box, location, counts, scale, polygon_code, struct.unpack_from("<f", font.data, at + 72)[0])


def _list_word(font: SSlugFile, number: int, offset: int) -> tuple[int, int]:
    """A glyph record's list word: the count (high 12 bits) and the first entry (low 20)."""
    at = HEADER + font.words[6] + GLYPH_RECORD * number + offset
    word = struct.unpack_from("<I", font.data, at)[0]  # pattern: ok (read checked the records fit)
    return word >> 20, word & 0xFFFFF


def kerning(font: SSlugFile, number: int) -> dict[int, float]:
    """The kerning pairs that end in glyph ``number``: the glyph before it -> the em added between the two (negative:
    closer). Empty for a font without a kerning table (font header word 14)."""
    if not font.words[14] or not 0 <= number < font.glyph_count:
        return {}
    count, first = _list_word(font, number, 100)
    at = HEADER + font.words[14] + 8 * first
    if count == 0 or at + 8 * count > len(font.data):
        return {}
    pairs = struct.unpack_from(f"<{2 * count}I", font.data, at)  # pattern: ok (length checked)
    values = struct.unpack_from(f"<{2 * count}f", font.data, at)  # pattern: ok (length checked)
    return {pairs[2 * k]: values[2 * k + 1] for k in range(count)}


@dataclass(frozen=True)
class SLigature:
    """A ligature that starts with a glyph: the glyphs that follow it, the glyph that replaces them all and the
    feature it belongs to (``STANDARD_LIGATURES``, ``DISCRETIONARY_LIGATURES``)."""

    following: tuple[int, ...]
    glyph: int
    feature: int


STANDARD_LIGATURES, DISCRETIONARY_LIGATURES = 2, 8  # a ligature record's feature (slug-font-format "Ligatures")
TABULAR_FIGURES = 0x40000  # a substitution's feature: the tabular form of a figure (slug-font-format)


def ligatures(font: SSlugFile, number: int) -> tuple[SLigature, ...]:
    """The ligatures that start with glyph ``number``, longest first as the font lists them; empty for a font without
    a ligature table (font header word 16) or a record that does not read."""
    if not font.words[16] or not 0 <= number < font.glyph_count:
        return ()
    count, at = _list_word(font, number, 108)
    at, out = HEADER + font.words[16] + 4 * at, []
    for _ in range(count):
        if at + 8 > len(font.data):
            return ()
        head, kind = struct.unpack_from("<2I", font.data, at)  # pattern: ok (length checked)
        length, following = head >> 16, kind & 0xFFFF
        if length != following + 4 or at + 4 * length > len(font.data):  # the length: header, kind, zero, glyph
            return ()
        words = struct.unpack_from(f"<{length}I", font.data, at)  # pattern: ok (length checked)
        out.append(SLigature(tuple(words[2 : 2 + following]), words[-1], head & 0xFFFF))
        at += 4 * length
    return tuple(out)


def substitutions(font: SSlugFile, number: int) -> dict[int, int]:
    """Glyph ``number``'s other forms by feature (``TABULAR_FIGURES`` ...): feature -> glyph; empty for a font without
    a substitution table (font header word 17)."""
    if not font.words[17] or not 0 <= number < font.glyph_count:
        return {}
    count, first = _list_word(font, number, 112)
    at = HEADER + font.words[17] + 8 * first
    if count == 0 or at + 8 * count > len(font.data):
        return {}
    pairs = struct.unpack_from(f"<{2 * count}I", font.data, at)  # pattern: ok (length checked)
    return {pairs[2 * k]: pairs[2 * k + 1] for k in range(count)}


def _band(font: SSlugFile, x: int, y: int) -> tuple[int, int]:
    at = 2 * (y * font.bands.width + x)
    return font.bands.values[at], font.bands.values[at + 1]


def _curve(font: SSlugFile, x: int, y: int) -> tuple[float, ...]:
    at = 4 * (y * font.curves.width + x)
    return font.curves.values[at : at + 6]  # this texel and the first two values of the next


def _root_code(y1: float, y2: float, y3: float) -> int:
    shift = (1 if y1 < 0 else 0) | (2 if y2 < 0 else 0) | (4 if y3 < 0 else 0)
    return (0x2E74 >> shift) & 0x0101


def _roots(p: tuple[float, ...], axis: int) -> tuple[float, float]:
    """Where the curve crosses the ray through the origin along the other axis (the shader's Solve*Poly)."""
    other = 1 - axis
    a = [p[i] - 2 * p[2 + i] + p[4 + i] for i in (0, 1)]
    b = [p[i] - p[2 + i] for i in (0, 1)]
    if abs(a[axis]) < 1 / 65536:
        t1 = t2 = p[axis] * 0.5 / b[axis] if b[axis] else 0.0
    else:
        d = math.sqrt(max(b[axis] * b[axis] - a[axis] * p[axis], 0.0))
        t1, t2 = (b[axis] - d) / a[axis], (b[axis] + d) / a[axis]
    return tuple((a[other] * t - b[other] * 2) * t + p[other] for t in (t1, t2))  # type: ignore[return-value]


def _band_coverage(font: SSlugFile, loc: tuple[int, int], texel: int, axis: int, origin: tuple, ppem: float):
    """The shader's horizontal (axis 1) or vertical (axis 0) coverage and weight over one band."""
    count, offset = _band(font, loc[0] + texel, loc[1])
    linear = loc[1] * font.bands.width + loc[0] + offset
    cover = weight = 0.0
    sign = 1.0 if axis == 1 else -1.0
    for k in range(count):
        cx, cy = font.bands.values[2 * (linear + k)], font.bands.values[2 * (linear + k) + 1]
        raw = _curve(font, cx, cy)
        p = tuple(raw[i] - origin[i % 2] for i in range(6))
        other = 1 - axis
        if max(p[other], p[2 + other], p[4 + other]) * ppem < -0.5:
            break
        code = _root_code(p[axis], p[2 + axis], p[4 + axis])
        if not code:
            continue
        r1, r2 = (r * ppem for r in _roots(p, axis))
        if code & 1:
            cover += sign * min(max(r1 + 0.5, 0.0), 1.0)
            weight = max(weight, min(max(1.0 - abs(r1) * 2.0, 0.0), 1.0))
        if code > 1:
            cover -= sign * min(max(r2 + 0.5, 0.0), 1.0)
            weight = max(weight, min(max(1.0 - abs(r2) * 2.0, 0.0), 1.0))
    return cover, weight


def coverage(font: SSlugFile, number: int, x: float, y: float, pixels_per_em: float) -> float:
    """How much of the pixel at em point (x, y) glyph ``number`` covers, 0 to 1, as the game's text shader reckons it
    (``RenderGlyph`` of ``functions_slug.fxh``)."""
    glyph = record(font, number)
    if not glyph.counts[0] or not glyph.counts[1]:
        return 0.0
    band_max = (glyph.counts[0] - 1, glyph.counts[1] - 1)
    index_x = min(max(int((x - glyph.box[0]) * glyph.scale[0]), 0), band_max[0])
    index_y = min(max(int((y - glyph.box[1]) * glyph.scale[1]), 0), band_max[1])
    x_cover, x_weight = _band_coverage(font, glyph.location, index_y, 1, (x, y), pixels_per_em)
    y_cover, y_weight = _band_coverage(font, glyph.location, band_max[1] + 1 + index_x, 0, (x, y), pixels_per_em)
    blended = abs(x_cover * x_weight + y_cover * y_weight) / max(x_weight + y_weight, 1 / 65536)
    return min(max(max(blended, min(abs(x_cover), abs(y_cover))), 0.0), 1.0)
