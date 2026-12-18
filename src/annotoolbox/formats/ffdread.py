"""Anno 2205's font descriptor (``data/ui/*.ffd``): the family a movie's font names, the glyph picture beside it, each
character's rectangle in it and its advance width (docs/formats/anno2205-ui-format.md, "Font descriptors").

``read(data)`` gives a ``SDescriptor``; a file of another layout raises ``ValueError``. The descriptor carries a whole
Flash ``DefineFont3`` tag (the advance widths and the vertical metrics, in 1/20480 em) and the glyph records of a
signed-distance picture (``<name>_1.png``): the character, its picture page, its rectangle (0 to 1) and its box.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

from .feuread import CFeuError, read_rect

HEADER = 8  # u8 version, u16 size, u8 page count, u16 glyph count, u16 length of the bytes that follow (a hash)
RECORD = 27  # a glyph's bytes: u16 code, u8 page, four f32, four i16
TAIL = 2  # a u16 after the last glyph: 1 on the three Roboto weights the distance-field settings name, else 0
VERSIONS = range(7, 10)
FONT3_HAS_LAYOUT, FONT3_WIDE_CODES, FONT3_WIDE_OFFSETS, FONT3_BOLD = 0x80, 0x04, 0x08, 0x01
ADVANCE_UNIT = 20480  # an advance is in 1/20480 em


@dataclass(frozen=True)
class SGlyph:
    code: int  # the Unicode character
    uv: tuple[float, float, float, float]  # its rectangle in the picture, 0 to 1 (left, top, right, bottom)
    box: tuple[
        int, int, int, int
    ]  # x, y, width, height in pixels at an em of ``size / 20`` (the game takes 2 off x and y)
    page: int = 0  # which picture of the descriptor
    advance: int | None = None  # in 1/20480 em; None for a glyph the font tag does not list (the bold file's)


@dataclass(frozen=True)
class SDescriptor:
    family: str  # as the font tag names it (``Roboto Light``)
    picture: str  # the first glyph picture's file name, beside the descriptor
    glyphs: tuple[SGlyph, ...]
    version: int = 0
    size: int = 0  # twips: 9600 is the 480-pixel em the glyph boxes are measured in
    pictures: tuple[str, ...] = ()
    ascent: int = 0  # the font tag's vertical metrics, 1/20480 em
    descent: int = 0
    leading: int = 0
    kerning_count: int = 0  # 0 in every shipped file, so no pair is read
    distance_field: int = 0  # the trailing word: 1 on the Roboto weights DistanceFieldUtils lists
    bold: bool = False  # the font tag's bold bit

    def has(self, char: str) -> bool:
        return any(glyph.code == ord(char) for glyph in self.glyphs)

    def advance(self, char: str) -> int | None:
        """The advance of a character in 1/20480 em, None when the descriptor has none."""
        return next((glyph.advance for glyph in self.glyphs if glyph.code == ord(char)), None)


@dataclass(frozen=True)
class _Font3:
    name: str
    bold: bool
    codes: tuple[int, ...]
    ascent: int
    descent: int
    leading: int
    advances: tuple[int, ...]
    kerning_count: int


def _unpack(fmt: str, data: bytes, offset: int = 0) -> tuple:
    """``struct.unpack_from`` that says ``ValueError`` for bytes that end too soon."""
    try:
        return struct.unpack_from(fmt, data, offset)
    except struct.error as error:
        raise ValueError(f"a font descriptor is cut off: {error}") from None


def _font3(swf: bytes) -> _Font3:
    """The ``DefineFont3`` body: name, code table and, with the layout flag, vertical metrics, advances and bounds."""
    _, flags, _, name_length = _unpack("<HBBB", swf)
    name = swf[5 : 5 + name_length].decode("utf-8", "replace")
    count = _unpack("<H", swf, 5 + name_length)[0]
    start = 7 + name_length
    offset_format = "<I" if flags & FONT3_WIDE_OFFSETS else "<H"
    code_table = start + _unpack(offset_format, swf, start + count * struct.calcsize(offset_format))[0]
    code_format = "H" if flags & FONT3_WIDE_CODES else "B"
    codes = _unpack(f"<{count}{code_format}", swf, code_table)
    position = code_table + count * struct.calcsize(code_format)
    if not flags & FONT3_HAS_LAYOUT:
        return _Font3(name, bool(flags & FONT3_BOLD), codes, 0, 0, 0, (), 0)
    ascent, descent, leading = _unpack("<hhh", swf, position)
    advances = _unpack(f"<{count}h", swf, position + 6)
    position += 6 + 2 * count
    for _ in range(count):  # the bounds table, read only to reach the kerning count
        _, position = read_rect(swf, position)
    kerning_count = _unpack("<H", swf, position)[0]
    return _Font3(name, bool(flags & FONT3_BOLD), codes, ascent, descent, leading, advances, kerning_count)


def _pictures(data: bytes, position: int, count: int) -> tuple[tuple[str, ...], int]:
    names = []
    for _ in range(count):
        end = data.find(b"\0", position)
        if end < 0:
            raise ValueError("a picture name has no end")
        names.append(data[position:end].decode("latin-1"))
        position = end + 1
    return tuple(names), position


def _glyphs(data: bytes, start: int, count: int, font: _Font3) -> tuple[SGlyph, ...]:
    advances = dict(zip(font.codes, font.advances, strict=False))
    glyphs = []
    for k in range(count):
        record = start + k * RECORD
        code, page = _unpack("<HB", data, record)
        uv = _unpack("<4f", data, record + 3)
        glyphs.append(SGlyph(code, uv, _unpack("<4h", data, record + 19), page, advances.get(code)))
    return tuple(glyphs)


def read(data: bytes) -> SDescriptor:
    """A font descriptor. Raises ``ValueError`` where the file does not follow the layout (it is checked, not trusted)."""
    try:
        return _read(data)
    except (struct.error, IndexError, CFeuError) as error:
        raise ValueError(f"a font descriptor does not read: {error}") from None


def _read(data: bytes) -> SDescriptor:
    if len(data) < HEADER + 4:
        raise ValueError("a font descriptor is longer than this")
    version, size, page_count, count, hash_length = _unpack("<BHBHH", data)
    if version not in VERSIONS:
        raise ValueError(f"font descriptor version {version}")
    position = HEADER + hash_length
    swf_length = _unpack("<I", data, position)[0]
    swf = data[position + 4 : position + 4 + swf_length]
    if len(swf) != swf_length:
        raise ValueError("the font tag runs past the end")
    font = _font3(swf)
    pictures, start = _pictures(data, position + 4 + swf_length, page_count)
    if len(data) - start - TAIL != count * RECORD:
        raise ValueError("the glyph records do not fill the rest of the file")
    glyphs = _glyphs(data, start, count, font)
    flag = _unpack("<H", data, len(data) - TAIL)[0]
    return SDescriptor(
        font.name, pictures[0] if pictures else "", glyphs, version, size, pictures, font.ascent, font.descent,
        font.leading, font.kerning_count, flag, font.bold,
    )  # fmt: skip
