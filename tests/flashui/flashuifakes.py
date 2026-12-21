"""Builders of flash UI movies and their shapes."""

from __future__ import annotations

import struct

from annotoolbox.formats import feuread, feushape, feuwrite
from annotoolbox.formats.feuread import SEditText, SExternalImage, SFontRef, SMatrix, STag
from annotoolbox.formats.feuwrite import CBitWriter, encode_matrix, encode_rect

PICTURE = "ExtractedFireFiles\\pngs\\UIAssets\\Button_Up.png"


ICON_PATH = ".\\PNGs\\icons\\icon_a.png"


def _place(char: int | None, depth: int, matrix: SMatrix | None = None, name: str | None = None) -> bytes:
    flags = (0x02 if char is not None else 0x01) | (0x04 if matrix else 0) | (0x20 if name else 0)
    body = bytes([flags]) + struct.pack("<H", depth) + (struct.pack("<H", char) if char is not None else b"")
    return body + (encode_matrix(matrix) if matrix else b"") + (name.encode() + b"\0" if name else b"")


def place_tag(depth: int, char: int | None = None, move: bool = False, matrix: SMatrix | None = None,
              cxform: tuple[tuple[int, ...], tuple[int, ...]] | None = None, ratio: int | None = None,
              name: str | None = None, clip_depth: int | None = None,
              blend: int | None = None, cache: bool | None = None, visible: bool | None = None) -> STag:  # fmt: skip
    """A PlaceObject2 (PlaceObject3 when it sets a blend mode, cache or visible byte); ``cxform`` is (multipliers/256
    as stored, offsets), four of each."""
    flags = (
        (0x01 if move else 0) | (0x02 if char is not None else 0) | (0x04 if matrix else 0) | (0x08 if cxform else 0)
    )
    flags |= (0x10 if ratio is not None else 0) | (0x20 if name else 0) | (0x40 if clip_depth is not None else 0)
    flags3 = (0x0200 if blend is not None else 0) | (0x0400 if cache is not None else 0)
    flags3 |= 0x2000 if visible is not None else 0
    body = bytes([flags]) + (bytes([flags3 >> 8]) if flags3 else b"") + struct.pack("<H", depth)
    body += struct.pack("<H", char) if char is not None else b""
    body += encode_matrix(matrix) if matrix else b""
    if cxform:
        writer = CBitWriter()
        writer.u(1, 1)
        writer.u(1, 1)
        writer.u(10, 4)
        for value in (*cxform[0], *cxform[1]):
            writer.u(value & 0x3FF, 10)
        body += writer.bytes()
    body += struct.pack("<H", ratio) if ratio is not None else b""
    body += name.encode() + b"\0" if name else b""
    body += struct.pack("<H", clip_depth) if clip_depth is not None else b""
    for value in (blend, cache, visible):
        body += bytes([int(value)]) if value is not None else b""
    return STag(feuread.PLACE_OBJECT3 if flags3 else feuread.PLACE_OBJECT2, body)


def _shape(cid: int, bitmap: int) -> bytes:
    """A 4 x 2 pixel rectangle filled with a picture (clipped, unsmoothed)."""
    body = struct.pack("<H", cid) + encode_rect((0, 80, 0, 40))
    body += bytes([1, feushape.BITMAP_CLIP_HARD]) + struct.pack("<H", bitmap) + encode_matrix(SMatrix(20, 0, 0, 20))
    w = CBitWriter()
    w.u(0, 8)  # no line styles
    w.u(1, 4)  # fill index bits
    w.u(0, 4)
    w.u(0, 1)  # style change: fill 1, move to 0,0
    w.u(0b00101, 5)
    w.u(1, 5)
    w.u(0, 1)
    w.u(0, 1)
    w.u(1, 1)
    for vertical, delta in ((0, 80), (1, 40), (0, -80), (1, -40)):
        w.u(1, 1)  # edge, straight, 9 bits, not general
        w.u(1, 1)
        w.u(7, 4)
        w.u(0, 1)
        w.u(vertical, 1)
        w.u(delta & 0x1FF, 9)
    w.u(0, 6)  # end of shape
    return body + w.bytes()


def abc_bytes(*strings: str) -> bytes:
    pool = bytes([0, 0, 0, len(strings) + 1]) + b"".join(bytes([len(s)]) + s.encode() for s in strings)
    return struct.pack("<HH", 16, 46) + pool + b"\x00\x01\x02rest of the code"


TEXT = SEditText(5, (0, 2000, 0, 400), 0x8000 | 0x0400 | 0x0100 | 0x20, 1, None, 240, (10, 20, 30, 255), None,
                (0, 0, 0, 0, 40), "", "Hello", b"")  # fmt: skip


def movie_bytes() -> bytes:
    """A small movie in the game's layout: a font, a picture, an atlas icon, a shape, a text, a sprite, code."""
    image = SExternalImage(2, 4, 2, PICTURE, 0, 0)
    icon = SExternalImage(3, 2, 2, ICON_PATH, 1, 0, ICON_PATH)
    font = SFontRef(1, "Roboto_Default.ffd", "Roboto", 0, (("English", "Roboto_Default.ffd"),))
    sprite = [
        STag(feuread.PLACE_OBJECT2, _place(4, 1, SMatrix(tx=100), "mcButton")),
        STag(feuread.PLACE_OBJECT3, bytes([0x06, 0x10]) + struct.pack("<HH", 2, 2) + encode_matrix(SMatrix())),
        STag(feuread.SHOW_FRAME, b""),
        STag(feuread.END, b""),
    ]
    tags = [
        STag(feuread.FILE_ATTRIBUTES, bytes([8, 0, 0, 0])),
        STag(feuread.EXPORTER, struct.pack("<I", 2), is_long=True),
        STag(feuread.FONT, feuwrite.encode_font(font)),
        STag(feuread.IMAGE, feuwrite.encode_image(image, feuread.IMAGE)),
        STag(feuread.ATLAS_IMAGE, feuwrite.encode_image(icon, feuread.ATLAS_IMAGE)),
        STag(feuread.ATLAS, b".\\blobs\\icons.bfd\0.\\blobs\\icons.png\0"),
        STag(feuread.DEFINE_SHAPE, _shape(4, 2)),
        STag(feuread.DEFINE_EDIT_TEXT, feuwrite.encode_edit_text(TEXT)),
        STag(feuread.DEFINE_SPRITE, struct.pack("<HH", 6, 1), children=sprite),
        STag(feuread.PLACE_OBJECT2, _place(6, 1, SMatrix(tx=200, ty=300), "mcRoot")),
        STag(feuread.PLACE_OBJECT2, _place(5, 2, SMatrix(tx=20, ty=20))),
        STag(feuread.DO_ABC, struct.pack("<I", 1) + b"\0" + abc_bytes("OnBackClicked", "Title")),
        STag(feuread.SYMBOL_CLASS, struct.pack("<HH", 1, 6) + b"menu:Button\0"),
        STag(feuread.SHOW_FRAME, b""),
        STag(feuread.END, b""),
    ]
    frame = encode_rect((0, 38400, 0, 21600)) + struct.pack("<HH", 30 << 8, 1)
    return feuwrite.write(feuread.SMovie(feuread.SIGNATURE, 12, frame, tags))


def rect_shape(cid: int, rgb=None, bitmap=None, kind=0x43, size=(80, 40)) -> bytes:
    """A rectangle at the origin (twips), solid ``rgb`` or filled with a picture (one pixel = one unit of 20)."""
    body = struct.pack("<H", cid) + encode_rect((0, size[0], 0, size[1])) + bytes([1])
    if bitmap is None:
        body += bytes([0]) + bytes(rgb)
    else:
        body += bytes([kind]) + struct.pack("<H", bitmap) + encode_matrix(SMatrix(20, 0, 0, 20))
    w = CBitWriter()
    w.u(0, 8)
    w.u(1, 4)
    w.u(0, 4)
    w.u(0, 1)
    w.u(0b00101, 5)
    w.u(1, 5)
    w.u(0, 1)
    w.u(0, 1)
    w.u(1, 1)
    for vertical, delta in ((0, size[0]), (1, size[1]), (0, -size[0]), (1, -size[1])):
        w.u(1, 1)
        w.u(1, 1)
        w.u(7, 4)
        w.u(0, 1)
        w.u(vertical, 1)
        w.u(delta & 0x1FF, 9)
    w.u(0, 6)
    return body + w.bytes()


def cxform_bytes(mult=None, add=None, bits=10) -> bytes:
    w = CBitWriter()
    w.u(1 if add else 0, 1)
    w.u(1 if mult else 0, 1)
    w.u(bits, 4)
    for group in (mult, add):
        for v in group or ():
            w.u(v & ((1 << bits) - 1), bits)
    return w.bytes()


def place_bytes(char, depth, matrix=None, cxform=b"", clip=None) -> bytes:
    flags = 0x02 | (0x04 if matrix else 0) | (0x08 if cxform else 0) | (0x40 if clip else 0)
    body = bytes([flags]) + struct.pack("<H", depth) + struct.pack("<H", char)
    body += (encode_matrix(matrix) if matrix else b"") + cxform
    return body + (struct.pack("<H", clip) if clip else b"")


def one_frame_movie(*tags: STag) -> feuread.SMovie:
    frame = encode_rect((0, 400, 0, 200)) + struct.pack("<HH", 30 << 8, 1)
    end = [STag(feuread.SHOW_FRAME, b""), STag(feuread.END, b"")]
    return feuread.read(feuwrite.write(feuread.SMovie(feuread.SIGNATURE, 12, frame, [*tags, *end])))


def timeline_movie(*tags: STag) -> feuread.SMovie:
    """A movie of the tags as given (they hold their own ``SHOW_FRAME`` tags), 400 x 200 twips, 30 frames a second."""
    shown = sum(tag.code == feuread.SHOW_FRAME for tag in tags)
    frame = encode_rect((0, 400, 0, 200)) + struct.pack("<HH", 30 << 8, shown)
    return feuread.read(feuwrite.write(feuread.SMovie(feuread.SIGNATURE, 12, frame, [*tags, STag(feuread.END, b"")])))


def texts_movie(abc: bytes) -> bytes:
    """A movie whose class ``Screen`` (the sprite 6) places a button ``btn`` (the sprite 7) over the text
    field ``TEXT``, and a second, unnamed field of the same text on the stage; ``abc`` is its code."""
    end = [STag(feuread.SHOW_FRAME, b""), STag(feuread.END, b"")]
    tags = [
        STag(feuread.DEFINE_EDIT_TEXT, feuwrite.encode_edit_text(TEXT)),
        STag(feuread.DEFINE_SPRITE, struct.pack("<HH", 7, 1), children=[STag(feuread.PLACE_OBJECT2, _place(5, 1)), *end]),
        STag(feuread.DEFINE_SPRITE, struct.pack("<HH", 6, 1),
             children=[STag(feuread.PLACE_OBJECT2, _place(7, 1, None, "btn")), *end]),
        STag(feuread.PLACE_OBJECT2, _place(6, 1, SMatrix(tx=200, ty=100), "mcScreen")),
        STag(feuread.PLACE_OBJECT2, _place(5, 2, SMatrix(tx=200, ty=1000))),
        STag(feuread.DO_ABC, struct.pack("<I", 1) + b"\0" + abc),
        STag(feuread.SYMBOL_CLASS, struct.pack("<HH", 1, 6) + b"Screen\0"),
        *end,
    ]  # fmt: skip
    frame = encode_rect((0, 8000, 0, 4000)) + struct.pack("<HH", 30 << 8, 1)
    return feuwrite.write(feuread.SMovie(feuread.SIGNATURE, 12, frame, tags))


def image_tag(cid: int, path: str, w: int, h: int) -> STag:
    return STag(feuread.IMAGE, feuwrite.encode_image(SExternalImage(cid, w, h, path, 0, 0), feuread.IMAGE))


def solid_picture(w, h, rgba):
    from PySide6.QtGui import QColor, QImage

    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(QColor(*rgba))
    return img


def label_tag(name: str) -> STag:
    return STag(feuread.FRAME_LABEL, name.encode() + b"\0")


def show_tag() -> STag:
    return STag(feuread.SHOW_FRAME, b"")


def move_tag(depth: int, tx: int, cxform: bytes = b"") -> STag:
    flags = 0x01 | 0x04 | (0x08 if cxform else 0)
    return STag(
        feuread.PLACE_OBJECT2,
        bytes([flags]) + struct.pack("<H", depth) + feuwrite.encode_matrix(SMatrix(tx=tx)) + cxform,
    )


def animated_movie() -> feuread.SMovie:
    """A shape on depth 1, held up the first frame and moved and half faded the second, a third frame; the first two
    carry the labels ``up`` and ``down``."""
    return timeline_movie(
        STag(feuread.DEFINE_SHAPE, rect_shape(1, (255, 0, 0))),
        label_tag("up"), STag(feuread.PLACE_OBJECT2, place_bytes(1, 1)), show_tag(),
        label_tag("down"), move_tag(1, 200, cxform_bytes((256, 256, 256, 128), ())), show_tag(),
        show_tag(),
    )  # fmt: skip
