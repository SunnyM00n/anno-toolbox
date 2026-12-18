"""zlib streams inflated no further than the size a file states, so a stream that holds more than it says (a bomb) is
refused before it is built.

``inflate`` is the entry; the RDA archives (``rda``) and 117's and 2070's savegames use it, each with its own error.
"""

from __future__ import annotations

import zlib

# [M] one file or table inflated. Measured over the six installs: the largest member is 2.03 GB (1800, a
# stored video), the largest compressed one 79.8 MB (1701); the cap is 4.2 times the first (rda-format "Limits")
MAX_INFLATED_BYTES = 1 << 33


def inflate(
    data: bytes, expected_size: int, error: type[ValueError] = ValueError, name: str = "data"
) -> tuple[bytes, zlib._Decompress]:
    """``data`` inflated, with the stream's decompressor (for its ``eof`` and ``unused_data``); never more than
    ``expected_size`` bytes are made. A size over ``MAX_INFLATED_BYTES``, corrupt data or more data than stated
    raise ``error`` (the caller's format error)."""
    if not 0 <= expected_size <= MAX_INFLATED_BYTES:
        raise error(f"{name} states {expected_size} bytes inflated")
    decompressor = zlib.decompressobj()
    try:
        out = decompressor.decompress(data, expected_size + 1)
    except zlib.error as problem:
        raise error(f"{name}: corrupt compressed data: {problem}") from None
    if len(out) > expected_size:
        raise error(f"{name} inflates to more than the {expected_size} bytes it states")
    return out, decompressor
