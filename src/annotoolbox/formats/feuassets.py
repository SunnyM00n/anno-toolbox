"""The files around Anno 2205's UI movies: the image size table, image atlases, dependency lists, the textures.

``CPngSizes`` is ``data/ui/pngsizes.dat`` (every UI image's size, read before a movie is drawn); ``CAtlas`` an image
atlas table ``data/ui/blobs/*.bfd`` (where each image sits in the atlas picture); ``read_dependencies`` a movie's
``.dep.xml``; ``rgba_dds`` / ``dds_rgba`` the uncompressed ``_0.dds`` texture beside each PNG. All read and written
byte for byte (docs/formats/anno2205-ui-format.md, "The files around a movie").
"""

from __future__ import annotations

import math
import struct
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from .feuread import CFeuError

SIZES_PATH = "data/ui/pngsizes.dat"
_SIZE_RECORD = struct.Struct("<260sII")  # path (NUL padded), width, height


class CPngSizes:
    """The size table: lower-case game path -> (width, height), in the file's order."""

    def __init__(self, raw: bytes = b"") -> None:
        if len(raw) % _SIZE_RECORD.size:
            raise CFeuError(f"{SIZES_PATH}: {len(raw)} bytes is not a whole number of {_SIZE_RECORD.size}-byte records")
        self.m_names: dict[str, str] = {}  # lower case -> the spelling stored
        self.m_sizes: dict[str, tuple[int, int]] = {}
        for name, width, height in _SIZE_RECORD.iter_unpack(raw):
            path = name.split(b"\0", 1)[0].decode("latin-1")
            self.m_names[path.lower()] = path
            self.m_sizes[path.lower()] = (width, height)

    def get(self, path: str) -> tuple[int, int] | None:
        return self.m_sizes.get(path.lower())

    def set(self, path: str, size_px: tuple[int, int]) -> None:
        """Change an image's size, or add the image at the end."""
        self.m_names.setdefault(path.lower(), path)
        self.m_sizes[path.lower()] = size_px

    def write(self) -> bytes:
        out = bytearray()
        for key, (width, height) in self.m_sizes.items():
            name = self.m_names[key].encode("latin-1")
            if len(name) >= 260:
                raise CFeuError(f"{SIZES_PATH}: path too long for its record: {self.m_names[key]}")
            out += _SIZE_RECORD.pack(name, width, height)
        return bytes(out)


@dataclass(frozen=True)
class SAtlasEntry:
    """One image of an atlas: its name, size and the six numbers that place it (a 2x3 matrix, twips)."""

    name: str  # ``.\\PNGs\\images\\icon_x.png``, as the movies' atlas images name it
    width: int
    height: int
    matrix: tuple[float, float, float, float, float, float]

    @property
    def quarter_turns(self) -> int:
        """How far the packer turned the image clockwise in the atlas, 0 to 3, from the signs of the scale terms
        (anno2205-ui-format "Image atlases"); a mirrored or skewed matrix is an error."""
        a, b, c, d = ((value > 1e-3) - (value < -1e-3) for value in self.matrix[:4])
        signs = (a, b, c, d)
        if signs not in _TURNS:
            raise CFeuError(f"{self.name}: an atlas matrix that is not a quarter turn: {self.matrix[:4]}")
        return _TURNS[signs]

    @property
    def footprint(self) -> tuple[int, int, int, int]:
        """The rectangle the image takes in the atlas picture: x, y, width, height (turned: width and height swap)."""
        corners = [self.atlas_pixel(i, j) for i in (0, self.width - 1) for j in (0, self.height - 1)]
        x, y = min(u for u, _ in corners), min(v for _, v in corners)
        return x, y, max(u for u, _ in corners) - x + 1, max(v for _, v in corners) - y + 1

    @property
    def origin(self) -> tuple[int, int]:
        """The top-left pixel of the image's footprint in the atlas picture."""
        return self.footprint[:2]

    def atlas_pixel(self, column: int, row: int) -> tuple[int, int]:
        """The atlas pixel that holds the image's pixel at ``column``, ``row``. In atlas pixels the matrix reads
        shape = 20 * turn * atlas + translation, the scale terms being 20 * atlas size / image size of a picture
        the movie treats as the image's size."""
        a, b, c, d, tx, ty = self.matrix
        x, y = column + 0.5 - tx / 20, row + 0.5 - ty / 20
        sign = [(value > 1e-3) - (value < -1e-3) for value in (a, b, c, d)]
        return math.floor(sign[0] * x + sign[1] * y), math.floor(sign[2] * x + sign[3] * y)


# the signs of (a, b, c, d) -> clockwise quarter turns: the image's x runs along the atlas's +x, +y, -x or -y
_TURNS = {(1, 0, 0, 1): 0, (0, -1, 1, 0): 1, (-1, 0, 0, -1): 2, (0, 1, -1, 0): 3}


def cut(entry: SAtlasEntry, sheet_width_px: int, rgba: bytes) -> bytes:
    """The image's RGBA pixels, upright, out of an atlas picture ``sheet_width_px`` wide."""
    if entry.quarter_turns == 0:
        x, y = entry.origin
        starts = (((y + row) * sheet_width_px + x) * 4 for row in range(entry.height))
        return b"".join(rgba[start : start + entry.width * 4] for start in starts)
    out = bytearray(entry.width * entry.height * 4)
    for row in range(entry.height):
        for column in range(entry.width):
            u, v = entry.atlas_pixel(column, row)
            at, to = (v * sheet_width_px + u) * 4, (row * entry.width + column) * 4
            out[to : to + 4] = rgba[at : at + 4]
    return bytes(out)


def turned(entry: SAtlasEntry, icon_rgba: bytes) -> bytes:
    """An upright image's RGBA pixels laid out as its footprint in the atlas (what ``cut`` reads back)."""
    if entry.quarter_turns == 0:
        return icon_rgba
    x, y, width, height = entry.footprint
    out = bytearray(width * height * 4)
    for row in range(entry.height):
        for column in range(entry.width):
            u, v = entry.atlas_pixel(column, row)
            at, to = (row * entry.width + column) * 4, ((v - y) * width + u - x) * 4
            out[to : to + 4] = icon_rgba[at : at + 4]
    return bytes(out)


class CAtlas:
    """An image atlas table (``.bfd``): a version byte, the entry count, the entries."""

    def __init__(self, raw: bytes) -> None:
        if len(raw) < 3:
            raise CFeuError("atlas table too short")
        self.m_version, count = struct.unpack_from("<BH", raw)
        position, self.m_entries = 3, []
        for _ in range(count):
            end = raw.find(b"\0", position)
            if end < 0:
                raise CFeuError("atlas entry name without its terminator")
            name = raw[position:end].decode("latin-1")
            width, height, m0, m1, m2, m3, m4, m5 = struct.unpack_from("<HH6f", raw, end + 1)
            self.m_entries.append(SAtlasEntry(name, width, height, (m0, m1, m2, m3, m4, m5)))
            position = end + 1 + 28
        if position != len(raw):
            raise CFeuError(f"atlas table: {len(raw) - position} bytes after the last entry")

    def find(self, name: str) -> SAtlasEntry | None:
        key = name.lower()
        return next((entry for entry in self.m_entries if entry.name.lower() == key), None)

    def write(self) -> bytes:
        out = bytearray(struct.pack("<BH", self.m_version, len(self.m_entries)))
        for entry in self.m_entries:
            out += entry.name.encode("latin-1") + b"\0" + struct.pack("<HH6f", entry.width, entry.height, *entry.matrix)
        return bytes(out)


@dataclass(frozen=True)
class SDependencies:
    """A movie's ``.dep.xml``: the textures it loads and, per language, its fonts with their glyph pictures."""

    textures: tuple[str, ...]
    fonts: dict[str, tuple[tuple[str, tuple[str, ...]], ...]]  # language -> (font file, its textures)


def read_dependencies(raw: bytes) -> SDependencies:
    try:
        root = ET.fromstring(raw.decode("utf-8-sig"))
    except (ET.ParseError, UnicodeDecodeError) as error:
        raise CFeuError(f"the dependency list is no XML: {error}") from error
    textures = tuple(texture.get("FileId", "") for texture in root.findall("Texture"))
    fonts = {}
    for lang in root.findall("Language"):
        fonts[lang.get("Name", "")] = tuple(
            (font.get("FileId", ""), tuple(texture.get("FileId", "") for texture in font.findall("Texture")))
            for font in lang.findall("FontDescriptor")
        )
    return SDependencies(textures, fonts)


# The textures: uncompressed 32-bit, one level, red-green-blue-alpha in memory (the masks below)
_DDS_FLAGS = 0x0002100F  # caps, height, width, pitch, pixel format, mipmap count
_DDS_PIXELS = struct.Struct("<II4sIIIII")  # size, flags, fourcc, bits, r, g, b, a masks
_DDS_RGBA = (32, 0x41, bytes(4), 32, 0x000000FF, 0x0000FF00, 0x00FF0000, 0xFF000000)


def rgba_dds(width_px: int, height_px: int, rgba: bytes) -> bytes:
    """An image as the game's UI texture: the header the shipped ones have, then the pixels."""
    if len(rgba) != width_px * height_px * 4:
        raise CFeuError(f"{len(rgba)} bytes of pixels for a {width_px}x{height_px} image")
    head = struct.pack(
        "<4sIIIIIII", b"DDS ", 124, _DDS_FLAGS, height_px, width_px, width_px * 4, 1, 1
    )  # depth 1, one level
    head += bytes(44) + _DDS_PIXELS.pack(*_DDS_RGBA) + struct.pack("<IIIII", 0x1000, 0, 0, 0, 0)
    return head + bytes(rgba)


def dds_rgba(raw: bytes) -> tuple[int, int, bytes]:
    """The size and RGBA pixels of a UI texture (only the uncompressed layout ``rgba_dds`` writes)."""
    if raw[:4] != b"DDS " or len(raw) < 128:
        raise CFeuError("not a DDS texture")
    height, width = struct.unpack_from("<II", raw, 12)
    if _DDS_PIXELS.unpack_from(raw, 76) != _DDS_RGBA:
        raise CFeuError("not an uncompressed 32-bit UI texture")
    return width, height, raw[128 : 128 + width * height * 4]
