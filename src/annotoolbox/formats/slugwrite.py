"""117's glyph data files written: a font's outlines as the curve and band textures its text shader reads.

``font_of(truetype)`` takes a TrueType font (``ttfread``) to an ``SSlugFont`` in em; ``write(font)`` lays it out as a
``.slug`` file: the headers, the keys, the glyph index and records, then the two textures. The layout and what is
left out (kerning, substitutions, bounding polygons) are in docs/formats/slug-font-format.md.
"""

from __future__ import annotations

import struct
from collections.abc import Iterable
from dataclasses import dataclass, field

from . import ttfread

VERSION = 0x720  # the version of LisboaSans and AlbertusNova
WIDTH = 4096  # both textures' width, as the shader assumes (kLogBandTextureWidth 12)
MAX_BANDS = 16  # [I] per direction: the library's own limit is not documented
HEADER, FONT_HEADER = 0x50, 0x70
GLYPH_RECORD = 128
CURVE_FORMAT, BAND_FORMAT = b"4FLH", b"2U61"  # 'HLF4' and '16U2' as stored
_EPSILON = 1 / 4096  # [I] a curve this close to a band still belongs to it (the half floats' rounding)

Point = tuple[float, float]
Segment = tuple[Point, Point | None, Point]  # start, control (None: a straight segment), end; em


@dataclass(frozen=True)
class SSlugGlyph:
    """One glyph in em: the code points that draw it, its advance and its closed contours."""

    code_points: tuple[int, ...]
    advance: float
    contours: tuple[tuple[Segment, ...], ...] = ()


@dataclass(frozen=True)
class SSlugFont:
    """A font as the file stores it, every length in em; ``glyphs[0]`` is the missing glyph. ``underline`` and
    ``strikeout`` are (thickness, bottom edge); ``subscript`` and ``superscript`` (scale x, y, offset x, y)."""

    glyphs: tuple[SSlugGlyph, ...]
    family: str = ""
    subfamily: str = ""
    metrics: tuple[float, float, float] = (0.0, 0.0, 0.0)  # ascent, descent, line gap (hhea)
    typo: tuple[float, float, float] = (0.0, 0.0, 0.0)
    heights: tuple[float, float] = (0.0, 0.0)  # cap height, x height
    subscript: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    superscript: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    underline: tuple[float, float] = (0.0, 0.0)
    strikeout: tuple[float, float] = (0.0, 0.0)


def half(value: float) -> float:
    """The value as a 16-bit float holds it: what the shader reads back."""
    return struct.unpack("<e", struct.pack("<e", value))[0]  # pattern: ok (its own pack)


def font_of(truetype: ttfread.STrueTypeFont, code_points: Iterable[int] | None = None) -> SSlugFont:
    """A TrueType font in em: glyph 0 the missing glyph, then one glyph per drawn glyph in the order of its first code
    point (``code_points``: only these; all of the character map by default)."""
    em = truetype.units_per_em
    wanted = sorted(truetype.cmap if code_points is None else set(code_points) & set(truetype.cmap))
    by_glyph: dict[int, list[int]] = {0: []}
    for code in wanted:
        by_glyph.setdefault(truetype.cmap[code], []).append(code)

    def outline(glyph: int) -> tuple[tuple[Segment, ...], ...]:
        return tuple(
            tuple(_scaled(segment, em) for segment in ttfread.quadratics(contour))
            for contour in ttfread.contours(truetype, glyph)
        )

    glyphs = tuple(
        SSlugGlyph(tuple(codes), truetype.advances[glyph] / em, tuple(c for c in outline(glyph) if c))
        for glyph, codes in by_glyph.items()
    )
    hhea = tuple(v / em for v in truetype.hhea)
    sub, sup = truetype.subscript, truetype.superscript
    return SSlugFont(
        glyphs,
        truetype.family,
        truetype.subfamily,
        hhea,  # type: ignore[arg-type]
        tuple(v / em for v in truetype.typo) if truetype.typo else hhea,  # type: ignore[arg-type]
        _heights(truetype, glyphs),
        (sub[0] / em, sub[1] / em, sub[2] / em, -sub[3] / em),  # the subscript's offset is stored downwards
        (sup[0] / em, sup[1] / em, sup[2] / em, sup[3] / em),
        (truetype.underline[0] / em, (truetype.underline[1] - truetype.underline[0]) / em),  # the top is stored
        (truetype.strikeout[0] / em, (truetype.strikeout[1] - truetype.strikeout[0]) / em),
    )


def _scaled(segment: ttfread.Segment, em: int) -> Segment:
    start, control, end = segment
    return (
        (start[0] / em, start[1] / em),
        None if control is None else (control[0] / em, control[1] / em),
        (end[0] / em, end[1] / em),
    )


def _heights(truetype: ttfread.STrueTypeFont, glyphs: tuple[SSlugGlyph, ...]) -> tuple[float, float]:
    """Cap and x height from ``OS/2``; without them the tops of ``H`` and ``x`` (the library's rule)."""
    if truetype.cap_height and truetype.x_height:
        return truetype.cap_height / truetype.units_per_em, truetype.x_height / truetype.units_per_em
    tops = {code: _box(glyph)[3] for glyph in glyphs for code in glyph.code_points if code in (0x48, 0x78)}
    return tops.get(0x48, 0.0), tops.get(0x78, 0.0)


def _box(glyph: SSlugGlyph) -> tuple[float, float, float, float]:
    points = [p for contour in glyph.contours for segment in contour for p in segment if p is not None]
    if not points:
        return (0.0, 0.0, 0.0, 0.0)
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (min(xs), min(ys), max(xs), max(ys))


@dataclass
class _SCurve:
    """A curve placed in the curve texture: its texel and its points as stored."""

    x: int
    y: int
    points: tuple[Point, Point, Point]

    def span(self, axis: int) -> tuple[float, float]:
        values = [p[axis] for p in self.points]
        return min(values), max(values)

    def is_flat(self, axis: int) -> bool:
        """Whether the curve is a straight segment along the other axis: no ray across ``axis`` meets it."""
        return self.points[0][axis] == self.points[1][axis] == self.points[2][axis]


@dataclass
class _STextures:
    """The two textures as flat lists of texels, filled row by row."""

    curves: list[tuple[float, float, float, float]] = field(default_factory=list)
    bands: list[tuple[int, int]] = field(default_factory=list)

    def add_contour(self, contour: tuple[Segment, ...]) -> list[_SCurve]:
        """A contour as one chain of texels in one row: each curve's start and control, the next texel its end."""
        need = len(contour) + 1
        if len(self.curves) % WIDTH + need > WIDTH:
            self.curves += [(0.0, 0.0, 0.0, 0.0)] * (WIDTH - len(self.curves) % WIDTH)
        out = []
        for start, control, end in contour:
            first, last = (half(start[0]), half(start[1])), (half(end[0]), half(end[1]))
            middle = last if control is None else (half(control[0]), half(control[1]))  # a line: on its end
            at = len(self.curves)
            self.curves.append((*first, *middle))
            out.append(_SCurve(at % WIDTH, at // WIDTH, (first, middle, last)))
        self.curves.append((half(contour[-1][2][0]), half(contour[-1][2][1]), 0.0, 0.0))
        return out

    def add_bands(self, lists: list[list[_SCurve]]) -> tuple[int, int]:
        """A glyph's band texels (in one row) and its curve lists after them; equal lists are stored once."""
        if len(self.bands) % WIDTH + len(lists) > WIDTH:
            self.bands += [(0, 0)] * (WIDTH - len(self.bands) % WIDTH)
        start = len(self.bands)
        self.bands += [(0, 0)] * len(lists)
        offsets: dict[tuple[tuple[int, int], ...], int] = {}
        for i, curves in enumerate(lists):
            refs = tuple((curve.x, curve.y) for curve in curves)
            if refs not in offsets:
                offsets[refs] = len(self.bands) - start
                self.bands += list(refs)
            self.bands[start + i] = (len(refs), offsets[refs])
        return start % WIDTH, start // WIDTH


def band_count(spans: list[tuple[float, float]], low: float, size: float) -> int:
    """The bands across one direction: the fewest curves in the fullest band, a band costing a quarter of a curve."""
    if not spans or size <= 0:
        return 1

    def cost(count: int) -> float:
        width = size / count
        fullest = max(
            sum(1 for lo, hi in spans if hi >= low + i * width - _EPSILON and lo <= low + (i + 1) * width + _EPSILON)
            for i in range(count)
        )
        return fullest + count / 4  # [I] the library's own choice is not documented

    return min(range(1, MAX_BANDS + 1), key=cost)


def band_lists(curves: list[_SCurve], axis: int, low: float, size: float, count: int) -> list[list[_SCurve]]:
    """The curves of each band across ``axis`` (1: horizontal bands, by y), each sorted by its far end along the
    other axis, the farthest first: the shader stops at the first curve wholly behind the pixel."""
    other = 1 - axis
    width = size / count if count else 0.0
    out = []
    for i in range(count):
        lo, hi = low + i * width - _EPSILON, low + (i + 1) * width + _EPSILON
        inside = [c for c in curves if not c.is_flat(axis) and c.span(axis)[1] >= lo and c.span(axis)[0] <= hi]
        out.append(sorted(inside, key=lambda c: -c.span(other)[1]))
    return out


def _glyph_record(glyph: SSlugGlyph, textures: _STextures) -> bytes:
    """A glyph's 128 bytes, its curves and bands added to the textures."""
    box = _box(glyph)
    curves = [curve for contour in glyph.contours for curve in textures.add_contour(contour)]
    location, counts, scale = (0, 0), (0, 0), (0.0, 0.0)
    if curves:
        width, height = max(box[2] - box[0], _EPSILON), max(box[3] - box[1], _EPSILON)
        vertical = band_count([c.span(0) for c in curves if not c.is_flat(0)], box[0], width)
        horizontal = band_count([c.span(1) for c in curves if not c.is_flat(1)], box[1], height)
        lists = band_lists(curves, 1, box[1], height, horizontal) + band_lists(curves, 0, box[0], width, vertical)
        location, counts = textures.add_bands(lists), (vertical, horizontal)
        scale = (vertical / width, horizontal / height)
    record = bytearray(GLYPH_RECORD)
    struct.pack_into("<4f2H2h2f", record, 0, *box, *location, *counts, *scale)
    struct.pack_into("<f", record, 72, glyph.advance)
    struct.pack_into("<f", record, 80, box[3])
    return bytes(record)


def _decoration(thickness: float, bottom: float, textures: _STextures) -> tuple[int, int]:
    """The underline or strikethrough: a rectangle from x 0 to 1, one band each way; its place in the band texture."""
    top = bottom + thickness
    corners = ((0.0, bottom), (1.0, bottom), (1.0, top), (0.0, top))
    contour = tuple((corners[i], None, corners[(i + 1) % 4]) for i in range(4))
    curves = textures.add_contour(contour)
    return textures.add_bands(band_lists(curves, 1, bottom, thickness, 1) + band_lists(curves, 0, 0.0, 1.0, 1))


def _keys(font: SSlugFont, boxes: list[tuple[float, float, float, float]], places: list[tuple[int, int]]) -> bytes:
    """The key table and the keys' data, as the 11 keys of LisboaSans."""
    shown = [box for box in boxes if box != (0.0, 0.0, 0.0, 0.0)]
    union = (
        (min(b[0] for b in shown), min(b[1] for b in shown), max(b[2] for b in shown), max(b[3] for b in shown))
        if shown
        else (0.0, 0.0, 0.0, 0.0)
    )
    entries = [
        (b"MTRC", struct.pack("<3f", *font.metrics)),
        (b"TYPO", struct.pack("<3f", *font.typo)),
        (b"HITE", struct.pack("<2f", *font.heights)),
        (b"BBOX", struct.pack("<8f", *union, 0.0, 0.0, 0.0, 0.0)),
        (b"SUBS", struct.pack("<4f", *font.subscript)),
        (b"SUPS", struct.pack("<4f", *font.superscript)),
        (b"NAME", _text(font.family)),
        (b"SNAM", _text(font.subfamily)),
        (b"UNDR", struct.pack("<2f2H", *font.underline, *places[0])),
        (b"STRK", struct.pack("<2f2H", *font.strikeout, *places[1])),
        (b"POLY", struct.pack("<if", 4, 1.0)),
    ]
    table, body = bytearray(), bytearray()
    for i, (tag, data) in enumerate(entries):
        table += tag[::-1] + struct.pack("<I", 8 * (len(entries) - i) + len(body))
        body += data
    return bytes(table + body)


def _text(value: str) -> bytes:
    data = value.encode("utf-8") + b"\0"
    return data + bytes(-len(data) % 4)


def _pad(body: bytearray) -> None:
    """Zeros up to the next 64-byte boundary of the file (the body follows the two headers)."""
    body += bytes(-(HEADER + FONT_HEADER + len(body)) % 64)


def _glyph_index(font: SSlugFont) -> tuple[int, bytes, bytes]:
    """The page count, the page index and the glyph index (256 glyph numbers per page that has any)."""
    numbers = {code: i for i, glyph in enumerate(font.glyphs) for code in glyph.code_points}
    page_count = (max(numbers) >> 8) + 1 if numbers else 1
    used = sorted({code >> 8 for code in numbers})
    pages = [used.index(page) if page in used else -1 for page in range(page_count)]
    index = bytearray()
    for page in used:
        index += struct.pack("<256i", *(numbers.get((page << 8) | k, 0) for k in range(256)))
    return page_count, struct.pack(f"<{page_count}h", *pages), bytes(index)


def write(font: SSlugFont) -> bytes:
    """The ``.slug`` file of ``font``."""
    if not font.glyphs:
        raise ValueError("a font needs at least its missing glyph")
    textures = _STextures()
    places = [_decoration(*font.underline, textures), _decoration(*font.strikeout, textures)]
    records = b"".join(_glyph_record(glyph, textures) for glyph in font.glyphs)
    page_count, pages, index = _glyph_index(font)
    body = bytearray(_keys(font, [_box(glyph) for glyph in font.glyphs], places))
    offsets = {}
    for name, part in (("pages", pages), ("index", index), ("glyphs", records)):
        _pad(body)
        offsets[name] = FONT_HEADER + len(body)
        body += part
    _pad(body)
    curve_rows, band_rows = -(-len(textures.curves) // WIDTH) or 1, -(-len(textures.bands) // WIDTH) or 1
    curve_at = HEADER + FONT_HEADER + len(body)
    band_at = curve_at + 8 * WIDTH * curve_rows
    words = [11, FONT_HEADER, page_count, offsets["pages"], offsets["index"], len(font.glyphs), offsets["glyphs"]]
    out = bytearray(b"guls" + struct.pack("<3I", VERSION, 0, 1) + bytes(16))
    out += CURVE_FORMAT + struct.pack("<2i3I", WIDTH, curve_rows, 0, 0, curve_at)
    out += BAND_FORMAT + struct.pack("<2i3I", WIDTH, band_rows, 0, 0, band_at)
    out += struct.pack("<28i", *words, *([0] * 21)) + body
    curves = textures.curves + [(0.0, 0.0, 0.0, 0.0)] * (WIDTH * curve_rows - len(textures.curves))
    bands = textures.bands + [(0, 0)] * (WIDTH * band_rows - len(textures.bands))
    out += struct.pack(f"<{4 * len(curves)}e", *(v for texel in curves for v in texel))
    out += struct.pack(f"<{2 * len(bands)}H", *(v for texel in bands for v in texel))
    return bytes(out)
