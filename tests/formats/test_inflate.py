"""``formats.inflate``: a stream is inflated no further than the size a file states."""

import zlib

import pytest

from annotoolbox.formats.inflate import MAX_INFLATED_BYTES, inflate


class CFakeError(ValueError):
    pass


def test_a_stream_of_the_stated_size_is_inflated_with_its_decompressor():
    doc, stream = inflate(zlib.compress(b"abc"), 3)
    assert doc == b"abc" and stream.eof and stream.unused_data == b""


def test_a_stream_that_holds_more_than_it_states_is_refused_without_building_it():
    bomb = zlib.compress(bytes(5_000_000), 9)  # 5 MB of zeros in about 5 KB
    with pytest.raises(CFakeError, match="more than the 0 bytes"):
        inflate(bomb, 0, CFakeError)
    with pytest.raises(CFakeError, match="more than the 100 bytes"):
        inflate(bomb, 100, CFakeError)


def test_a_stated_size_beyond_the_cap_or_below_zero_is_refused_before_inflating():
    with pytest.raises(CFakeError, match="states"):
        inflate(zlib.compress(b"abc"), MAX_INFLATED_BYTES + 1, CFakeError)
    with pytest.raises(CFakeError, match="states"):
        inflate(zlib.compress(b"abc"), -1, CFakeError)


def test_corrupt_data_is_the_callers_error_with_the_name():
    with pytest.raises(CFakeError, match="meta.a7s: corrupt"):
        inflate(b"\x78\x9cnot zlib", 10, CFakeError, "meta.a7s")


def test_a_stream_cut_short_gives_what_it_holds_and_no_end():
    doc, stream = inflate(zlib.compress(b"abcdef" * 10)[:12], 60)
    assert doc.startswith(b"abc") and not stream.eof
