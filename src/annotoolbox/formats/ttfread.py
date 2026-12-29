"""TrueType font files (``glyf`` outlines): the character map, the metrics and each glyph's contours.

``read(data)`` gives an ``STrueTypeFont``; ``contours(font, glyph)`` a glyph's points (composites resolved) and
``quadratics(contour)`` its segments with the implied points between two off-curve points. CFF fonts are refused.
The tables follow Microsoft's OpenType specification; what the glyph data writer takes from them is in
docs/formats/slug-font-format.md ("The key table").
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from .errors import CFormatError

_ON_CURVE, _X_SHORT, _Y_SHORT, _REPEAT, _X_SAME, _Y_SAME = 1, 2, 4, 8, 16, 32
_ARGS_WORDS, _ARGS_XY, _SCALE, _MORE, _XY_SCALE, _TWO_BY_TWO = 1, 2, 8, 32, 64, 128
MAX_DEPTH = 8  # composite glyphs nested deeper than this are refused (a loop in a damaged file)

Point = tuple[float, float, bool]  # x, y in font units, on the curve
Segment = tuple[
    tuple[float, float], tuple[float, float] | None, tuple[float, float]
]  # start, control (None: a line), end


class CTrueTypeError(CFormatError):
    """A file that is not a TrueType font with ``glyf`` outlines, or a damaged one."""


@dataclass
class STrueTypeFont:
    """The tables of one font, in font units (``units_per_em`` to the em). ``cmap`` maps a code point to a glyph;
    ``strikeout`` and ``underline`` are (size, position), ``subscript`` and ``superscript`` (x size, y size, x offset,
    y offset)."""

    units_per_em: int
    glyph_count: int
    cmap: dict[int, int] = field(default_factory=dict)
    advances: list[int] = field(default_factory=list)
    hhea: tuple[int, int, int] = (0, 0, 0)  # ascender, descender, line gap
    typo: tuple[int, int, int] | None = None
    cap_height: int = 0
    x_height: int = 0
    subscript: tuple[int, int, int, int] = (0, 0, 0, 0)
    superscript: tuple[int, int, int, int] = (0, 0, 0, 0)
    strikeout: tuple[int, int] = (0, 0)
    underline: tuple[int, int] = (0, 0)
    family: str = ""
    subfamily: str = ""
    glyf: bytes = b""
    loca: list[int] = field(default_factory=list)


def _tables(data: bytes) -> dict[bytes, bytes]:
    if len(data) < 12 or data[:4] not in (b"\x00\x01\x00\x00", b"true"):
        raise CTrueTypeError("not a TrueType font (a CFF font or another file)")
    count = struct.unpack_from(">H", data, 4)[0]  # pattern: ok (caller guards)
    if len(data) < 12 + 16 * count:
        raise CTrueTypeError("the table directory is cut short")
    out = {}
    for i in range(count):
        tag, _checksum, offset, length = struct.unpack_from(">4sIII", data, 12 + 16 * i)
        if offset + length > len(data):
            raise CTrueTypeError(f"table {tag.decode('latin-1')} lies past the end of the file")
        out[tag] = data[offset : offset + length]
    return out


def _need(tables: dict[bytes, bytes], tag: bytes, size: int) -> bytes:
    table = tables.get(tag, b"")
    if len(table) < size:
        raise CTrueTypeError(f"table {tag.decode('latin-1')} is missing or too short")
    return table


def read(data: bytes) -> STrueTypeFont:
    """The font of a ``.ttf`` file; ``CTrueTypeError`` for anything else."""
    try:
        return _read(data)
    except (struct.error, IndexError) as error:
        raise CTrueTypeError(f"the font is damaged: {error}") from error


def _read(data: bytes) -> STrueTypeFont:
    tables = _tables(data)
    head, maxp, hhea = _need(tables, b"head", 54), _need(tables, b"maxp", 6), _need(tables, b"hhea", 36)
    units_per_em = struct.unpack_from(">H", head, 18)[0]  # pattern: ok (caller guards)
    long_loca = struct.unpack_from(">h", head, 50)[0] == 1
    if not units_per_em:
        raise CTrueTypeError("the font has no units per em")
    glyph_count = struct.unpack_from(">H", maxp, 4)[0]
    font = STrueTypeFont(units_per_em, glyph_count, hhea=struct.unpack_from(">hhh", hhea, 4))
    font.advances = _advances(tables, glyph_count, struct.unpack_from(">H", hhea, 34)[0])
    font.loca = _loca(_need(tables, b"loca", 2 * (glyph_count + 1)), glyph_count, long_loca)
    font.glyf = tables.get(b"glyf", b"")
    if not font.glyf:
        raise CTrueTypeError("the font has no glyf outlines")
    font.cmap = character_map(tables.get(b"cmap", b""), glyph_count)
    _read_os2(tables.get(b"OS/2", b""), font)
    post = tables.get(b"post", b"")
    if len(post) >= 12:
        position, thickness = struct.unpack_from(">hh", post, 8)
        font.underline = (thickness, position)
    font.family, font.subfamily = _name(tables.get(b"name", b""), 1), _name(tables.get(b"name", b""), 2)
    return font


def _advances(tables: dict[bytes, bytes], glyph_count: int, metric_count: int) -> list[int]:
    hmtx = _need(tables, b"hmtx", 4 * metric_count)
    if not metric_count:
        raise CTrueTypeError("the font has no horizontal metrics")
    advances = [struct.unpack_from(">H", hmtx, 4 * i)[0] for i in range(metric_count)]  # pattern: ok (caller guards)
    return advances + [advances[-1]] * max(glyph_count - metric_count, 0)


def _loca(loca: bytes, glyph_count: int, is_long_loca: bool) -> list[int]:
    if is_long_loca:
        if len(loca) < 4 * (glyph_count + 1):
            raise CTrueTypeError("table loca is too short")
        return list(struct.unpack_from(f">{glyph_count + 1}I", loca))  # pattern: ok (caller guards)
    return [2 * v for v in struct.unpack_from(f">{glyph_count + 1}H", loca)]


def _read_os2(os2: bytes, font: STrueTypeFont) -> None:
    if len(os2) < 78:
        return
    font.subscript = struct.unpack_from(">hhhh", os2, 10)  # pattern: ok (caller guards)
    font.superscript = struct.unpack_from(">hhhh", os2, 18)
    font.strikeout = struct.unpack_from(">hh", os2, 26)
    font.typo = struct.unpack_from(">hhh", os2, 68)
    if struct.unpack_from(">H", os2, 0)[0] >= 2 and len(os2) >= 90:
        font.x_height, font.cap_height = struct.unpack_from(">hh", os2, 86)


def _name(table: bytes, name_id: int) -> str:
    """A name of the ``name`` table: the Windows Unicode entry (English first), else the Mac Roman one."""
    if len(table) < 6:
        return ""
    count, strings = struct.unpack_from(">HH", table, 2)  # pattern: ok (caller guards)
    found: dict[tuple[int, int], str] = {}
    for i in range(min(count, (len(table) - 6) // 12)):
        platform, _encoding, language, number, length, offset = struct.unpack_from(">6H", table, 6 + 12 * i)
        raw = table[strings + offset : strings + offset + length]
        if number == name_id and platform == 3:
            found[(0 if language == 0x409 else 1, 0)] = raw.decode("utf-16-be", "replace")
        elif number == name_id and platform == 1:
            found[(2, 0)] = raw.decode("mac-roman", "replace")
    return found[min(found)] if found else ""


def table(data: bytes, tag: bytes, at: int = 0) -> bytes:
    """One table of the font whose directory starts at ``at`` (0, or a font's offset inside a ``.ttc`` collection,
    whose table offsets count from the file's start); b"" when the font has none. Any outline kind: CFF fonts too."""
    try:
        for i in range(struct.unpack_from(">H", data, at + 4)[0]):
            found, _checksum, offset, length = struct.unpack_from(">4sIII", data, at + 12 + 16 * i)
            if found == tag:
                if offset + length > len(data):
                    raise CTrueTypeError(f"table {tag.decode('latin-1')} lies past the end of the file")
                return data[offset : offset + length]
    except struct.error as error:
        raise CTrueTypeError(f"the table directory is damaged: {error}") from error
    return b""


def collection(data: bytes) -> tuple[int, ...]:
    """Where each font's table directory starts: one font at 0, or every font of a ``.ttc`` collection."""
    if data[:4] != b"ttcf":
        return (0,)
    try:
        count = struct.unpack_from(">I", data, 8)[0]
        return struct.unpack_from(f">{count}I", data, 12)
    except struct.error as error:
        raise CTrueTypeError(f"the collection's header is damaged: {error}") from error


def character_map(cmap: bytes, glyph_count: int | None = None) -> dict[int, int]:
    """Code point -> glyph of the Unicode subtables (formats 0, 4, 6, 12 and 13; Windows and Unicode platforms, the
    Mac tables being old code pages). ``glyph_count`` drops glyphs past the font's last; None keeps every glyph."""
    if len(cmap) < 4:
        return {}
    out: dict[int, int] = {}
    budget = [2 * 0x110000]  # a font maps each code point once per subtable kind at most
    read: set[int] = (
        set()
    )  # fonts share a subtable between records (Windows and Unicode): it is read, and charged, once
    try:
        for i in range(struct.unpack_from(">H", cmap, 2)[0]):
            platform, _encoding, offset = struct.unpack_from(">HHI", cmap, 4 + 8 * i)
            if platform in (0, 3) and offset + 2 <= len(cmap) and offset not in read:
                read.add(offset)
                _subtable(cmap, offset, out, budget)
    except (struct.error, IndexError) as error:
        raise CTrueTypeError(f"the cmap table is damaged: {error}") from error
    return {code: glyph for code, glyph in out.items() if 0 < glyph and (glyph_count is None or glyph < glyph_count)}


def _u16(data: bytes, at: int) -> int:
    return struct.unpack_from(">H", data, at)[0]  # pattern: ok (caller guards)


def _keep(out: dict[int, int], code: int, glyph: int) -> None:
    """The first subtable that draws a code point wins; glyph 0 (the missing glyph) leaves it to the next one."""
    if glyph:
        out.setdefault(code, glyph)


def _spend(budget: list[int], count: int) -> None:
    """Count ``count`` mapped codes against the table's budget: ranges that overlap cannot make the read run for ever."""
    budget[0] -= count
    if budget[0] < 0:
        raise CTrueTypeError("the cmap table maps far more codes than Unicode has")


def _subtable(cmap: bytes, at: int, out: dict[int, int], budget: list[int]) -> None:
    kind = _u16(cmap, at)
    if kind == 4:
        _format4(cmap, at, out, budget)
    elif kind in (12, 13):  # 13 maps a whole range to one glyph (the last-resort fonts)
        groups = struct.unpack_from(">I", cmap, at + 12)[0]  # pattern: ok (caller guards)
        if at + 16 + 12 * groups > len(cmap):
            raise CTrueTypeError("the cmap groups lie past the end of the table")
        records = list(struct.iter_unpack(">III", cmap[at + 16 : at + 16 + 12 * groups]))
        _spend(budget, sum(max(min(end, 0x10FFFF) - start + 1, 0) for start, end, _glyph in records))
        for start, end, glyph in records:
            for code in range(start, min(end, 0x10FFFF) + 1):
                _keep(out, code, glyph if kind == 13 else glyph + code - start)
    elif kind == 6:
        first, count = _u16(cmap, at + 6), _u16(cmap, at + 8)
        for i in range(count):
            _keep(out, first + i, _u16(cmap, at + 10 + 2 * i))
    elif kind == 0:
        for code in range(256):
            _keep(out, code, cmap[at + 6 + code])


def _format4(cmap: bytes, at: int, out: dict[int, int], budget: list[int]) -> None:
    segments = _u16(cmap, at + 6) // 2
    ends, starts = at + 14, at + 16 + 2 * segments
    deltas, ranges = starts + 2 * segments, starts + 4 * segments
    spans = ((_u16(cmap, ends + 2 * i), _u16(cmap, starts + 2 * i)) for i in range(segments))
    _spend(budget, sum(max(min(end, 0xFFFE) - start + 1, 0) for end, start in spans))
    for i in range(segments):
        end, start = _u16(cmap, ends + 2 * i), _u16(cmap, starts + 2 * i)
        delta, offset = _u16(cmap, deltas + 2 * i), _u16(cmap, ranges + 2 * i)
        for code in range(start, min(end, 0xFFFE) + 1):
            if not offset:
                _keep(out, code, (code + delta) & 0xFFFF)
                continue
            where = ranges + 2 * i + offset + 2 * (code - start)
            glyph = _u16(cmap, where) if where + 2 <= len(cmap) else 0
            if glyph:  # 0 in the glyph array is the missing glyph, before and after the delta
                _keep(out, code, (glyph + delta) & 0xFFFF)


def _simple(data: bytes, at: int, count: int) -> list[list[Point]]:
    ends = struct.unpack_from(f">{count}H", data, at + 10)  # pattern: ok (caller guards)
    total = ends[-1] + 1 if ends else 0
    at += 10 + 2 * count
    at += 2 + struct.unpack_from(">H", data, at)[0]  # the hinting instructions
    flags: list[int] = []
    while len(flags) < total:
        flag = data[at]
        at += 1
        repeat = 0
        if flag & _REPEAT:
            repeat = data[at]
            at += 1
        flags += [flag] * (repeat + 1)
    xs, at = _coordinates(data, at, flags[:total], _X_SHORT, _X_SAME)
    ys, at = _coordinates(data, at, flags[:total], _Y_SHORT, _Y_SAME)
    points = [(float(x), float(y), bool(f & _ON_CURVE)) for x, y, f in zip(xs, ys, flags, strict=False)]
    out, start = [], 0
    for end in ends:
        out.append(points[start : end + 1])
        start = end + 1
    return out


def _coordinates(data: bytes, at: int, flags: list[int], short: int, same: int) -> tuple[list[int], int]:
    values, value = [], 0
    for flag in flags:
        if flag & short:
            step = data[at]
            at += 1
            value += step if flag & same else -step
        elif not flag & same:
            value += struct.unpack_from(">h", data, at)[0]  # pattern: ok (caller guards)
            at += 2
        values.append(value)
    return values, at


def contours(font: STrueTypeFont, glyph: int, depth: int = 0) -> list[list[Point]]:
    """A glyph's contours in font units, a composite's parts placed by their offsets and scales."""
    if not 0 <= glyph < font.glyph_count or depth > MAX_DEPTH:
        raise CTrueTypeError(f"glyph {glyph} does not exist or nests too deep")
    start, end = font.loca[glyph], font.loca[glyph + 1]
    if end <= start:
        return []
    try:
        count = struct.unpack_from(">h", font.glyf, start)[0]
        if count >= 0:
            return _simple(font.glyf, start, count)
        return _composite(font, start + 10, depth)
    except (struct.error, IndexError) as error:
        raise CTrueTypeError(f"glyph {glyph} is damaged: {error}") from error


def _composite(font: STrueTypeFont, at: int, depth: int) -> list[list[Point]]:
    out: list[list[Point]] = []
    while True:
        flags, part = struct.unpack_from(">HH", font.glyf, at)  # pattern: ok (caller guards)
        at += 4
        if flags & _ARGS_WORDS:
            dx, dy = struct.unpack_from(">hh", font.glyf, at)
            at += 4
        else:
            dx, dy = struct.unpack_from(">bb", font.glyf, at)
            at += 2
        if not flags & _ARGS_XY:
            dx = dy = 0  # placed by matching points: rare, the part keeps its own place
        matrix = (1.0, 0.0, 0.0, 1.0)
        if flags & _SCALE:
            scale = struct.unpack_from(">h", font.glyf, at)[0] / 16384
            matrix, at = (scale, 0.0, 0.0, scale), at + 2
        elif flags & _XY_SCALE:
            sx, sy = (v / 16384 for v in struct.unpack_from(">hh", font.glyf, at))
            matrix, at = (sx, 0.0, 0.0, sy), at + 4
        elif flags & _TWO_BY_TWO:
            matrix, at = tuple(v / 16384 for v in struct.unpack_from(">hhhh", font.glyf, at)), at + 8
        a, b, c, d = matrix
        for contour in contours(font, part, depth + 1):
            out.append([(a * x + c * y + dx, b * x + d * y + dy, on) for x, y, on in contour])
        if not flags & _MORE:
            return out


def quadratics(contour: list[Point]) -> list[Segment]:
    """A closed contour as lines and quadratic curves: between two off-curve points lies an on-curve point midway."""
    if len(contour) < 2:
        return []
    points = list(contour)
    if not points[0][2]:  # start on a curve point: the last one, or the midpoint of the first two
        last = points[-1]
        start = last if last[2] else ((points[0][0] + last[0]) / 2, (points[0][1] + last[1]) / 2, True)
        points = [start, *points[:-1]] if last[2] else [start, *points]
    out: list[Segment] = []
    current = (points[0][0], points[0][1])
    control: tuple[float, float] | None = None
    for x, y, on in [*points[1:], points[0]]:
        if on:
            out.append((current, control, (x, y)))
            current, control = (x, y), None
        elif control is None:
            control = (x, y)
        else:
            middle = ((control[0] + x) / 2, (control[1] + y) / 2)
            out.append((current, control, middle))
            current, control = middle, (x, y)
    return [segment for segment in out if segment[0] != segment[2] or segment[1] is not None]
