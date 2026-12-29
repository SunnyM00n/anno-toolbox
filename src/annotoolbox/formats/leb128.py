"""LEB128 numbers: an unsigned whole number in groups of seven bits, low group first, the top bit set on every
byte but the last. The Phoenix UI files' counts, FileDB's sizes and the Flash byte code's ``u30`` are all this form.
``encode`` and ``decode`` are the two functions.
"""

from __future__ import annotations

from .errors import CFormatError

MAX_BYTES = 10  # ten groups of seven bits cover 64 bits


class CLeb128Error(CFormatError):
    """A number that is longer than 64 bits allow."""


class CLeb128CutError(CLeb128Error, IndexError):
    """Bytes that end inside a number (also an ``IndexError``, as callers expect)."""


def encode(value: int) -> bytes:
    """``value`` (0 or more) as LEB128 bytes."""
    if value < 0:
        raise CLeb128Error("LEB128 here is unsigned")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        out.append(byte | (0x80 if value else 0))
        if not value:
            return bytes(out)


def decode(data: bytes, offset_bytes: int = 0, most: int = 0) -> tuple[int, int]:
    """``(value, position after it)`` of the number at ``offset_bytes``; ``most`` ends it after that many bytes whatever the
    last one says (the byte code's ``u30`` is five at most). A number of more than ``MAX_BYTES`` bytes raises
    ``CLeb128Error`` (no 64-bit value needs more); bytes that end inside a number raise ``CLeb128CutError``, which is
    an ``IndexError`` too."""
    value = shift = 0
    while True:
        if offset_bytes >= len(data):
            raise CLeb128CutError(f"the bytes end inside a LEB128 number at {offset_bytes}")
        byte = data[offset_bytes]
        offset_bytes += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80 or shift == 7 * most:
            return value, offset_bytes
        if shift >= 7 * MAX_BYTES:
            raise CLeb128Error(f"a LEB128 number of more than {MAX_BYTES} bytes")
