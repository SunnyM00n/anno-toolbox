"""TrueType font files for the tests: a few glyphs of squares and curves, built table by table."""

from __future__ import annotations

import struct

UNITS = 1000
# glyph id -> contours of (x, y, on curve); 0 the missing glyph, 1 a space without contours
BOX = [[(100, 0, True), (100, 700, True), (500, 700, True), (500, 0, True)]]
RING = [  # a square with a square hole (the hole runs the other way)
    [(100, 0, True), (100, 700, True), (600, 700, True), (600, 0, True)],
    [(250, 200, True), (450, 200, True), (450, 500, True), (250, 500, True)],
]
ROUND = [[(100, 300, False), (300, 600, False), (500, 300, False), (300, 0, False)]]  # only off-curve points
GLYPHS = {0: BOX, 1: [], 2: BOX, 3: RING, 4: ROUND}
CMAP = {0x20: 1, 0x48: 2, 0x4F: 3, 0x6F: 4, 0x1F600: 2}  # space, H, O, o and one code point beyond the BMP
ADVANCE = 650
COMPOSITE = 5  # glyph 5: glyph 2 moved by (50, 100)


def _glyph(contours: list[list[tuple[int, int, bool]]]) -> bytes:
    if not contours:
        return b""
    points = [p for contour in contours for p in contour]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    ends, total = [], -1
    for contour in contours:
        total += len(contour)
        ends.append(total)
    out = struct.pack(">hhhhh", len(contours), min(xs), min(ys), max(xs), max(ys))
    out += struct.pack(f">{len(ends)}H", *ends) + struct.pack(">H", 0)
    out += bytes(1 if on else 0 for _x, _y, on in points)  # each coordinate a full delta
    last = 0
    for x in xs:
        out += struct.pack(">h", x - last)
        last = x
    last = 0
    for y in ys:
        out += struct.pack(">h", y - last)
        last = y
    return out + bytes(-len(out) % 4)


def _composite(part: int, dx: int, dy: int) -> bytes:
    return struct.pack(">hhhhh", -1, 0, 0, 0, 0) + struct.pack(">HHhh", 0x0001 | 0x0002, part, dx, dy)


def _cmap(mapping: dict[int, int]) -> bytes:
    bmp = sorted(code for code in mapping if code <= 0xFFFF)
    segments = [(code, code, (mapping[code] - code) & 0xFFFF) for code in bmp] + [(0xFFFF, 0xFFFF, 1)]
    count = len(segments)
    format4 = struct.pack(">HHHHHHH", 4, 16 + 8 * count, 0, 2 * count, 0, 0, 0)
    format4 += struct.pack(f">{count}H", *(s[1] for s in segments)) + b"\0\0"
    format4 += struct.pack(f">{count}H", *(s[0] for s in segments))
    format4 += struct.pack(f">{count}H", *(s[2] for s in segments)) + bytes(2 * count)
    groups = sorted(mapping.items())
    format12 = struct.pack(">HHIII", 12, 0, 16 + 12 * len(groups), 0, len(groups))
    format12 += b"".join(struct.pack(">III", code, code, glyph) for code, glyph in groups)
    head = struct.pack(">HHHHIHHI", 0, 2, 3, 1, 20, 3, 10, 20 + len(format4))
    return head + format4 + format12


def _name(family: str, subfamily: str) -> bytes:
    strings = [family.encode("utf-16-be"), subfamily.encode("utf-16-be")]
    records, offset = b"", 0
    for number, raw in enumerate(strings, start=1):
        records += struct.pack(">6H", 3, 1, 0x409, number, len(raw), offset)
        offset += len(raw)
    return struct.pack(">HHH", 0, len(strings), 6 + len(records)) + records + b"".join(strings)


def _os2() -> bytes:
    out = bytearray(96)
    struct.pack_into(">H", out, 0, 4)
    struct.pack_into(">hhhh", out, 10, 650, 600, 0, 75)  # subscript
    struct.pack_into(">hhhh", out, 18, 650, 600, 0, 350)  # superscript
    struct.pack_into(">hh", out, 26, 50, 300)  # strikeout size, position
    struct.pack_into(">hhh", out, 68, 750, -250, 200)  # typo ascender, descender, line gap
    struct.pack_into(">hh", out, 86, 500, 700)  # x height, cap height
    return bytes(out)


def truetype(family: str = "Test Sans", subfamily: str = "Regular", mapping: dict[int, int] | None = None) -> bytes:
    """A TrueType file: glyphs 0 to 4 of ``GLYPHS`` and the composite ``COMPOSITE``, mapped by ``mapping``."""
    bodies = [_glyph(GLYPHS[g]) for g in range(5)] + [_composite(2, 50, 100) + b"\0\0"]
    loca, at = [], 0
    for body in bodies:
        loca.append(at)
        at += len(body)
    loca.append(at)
    count = len(bodies)
    tables = {
        b"head": struct.pack(">IIIIHH", 0x10000, 0x10000, 0, 0x5F0F3CF5, 0, UNITS) + bytes(30) + struct.pack(">hh", 1, 0),  # long loca
        b"hhea": struct.pack(">I", 0x10000) + struct.pack(">hhh", 800, -200, 90) + bytes(24) + struct.pack(">H", count),
        b"maxp": struct.pack(">IH", 0x5000, count),
        b"hmtx": b"".join(struct.pack(">Hh", ADVANCE if g else 500, 100) for g in range(count)),
        b"loca": struct.pack(f">{count + 1}I", *loca),
        b"glyf": b"".join(bodies),
        b"cmap": _cmap(CMAP if mapping is None else mapping),
        b"OS/2": _os2(),
        b"post": struct.pack(">IIhh", 0x30000, 0, -100, 50) + bytes(20),
        b"name": _name(family, subfamily),
    }  # fmt: skip
    offset = 12 + 16 * len(tables)
    directory, data = b"", b""
    for tag, table in tables.items():
        directory += struct.pack(">4sIII", tag, 0, offset + len(data), len(table))
        data += table + bytes(-len(table) % 4)
    return struct.pack(">IHHHH", 0x10000, len(tables), 0, 0, 0) + directory + data
