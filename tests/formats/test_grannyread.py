"""``grannyread`` and ``grannyoodle`` on damaged sections and type trees: the readers' own errors, no huge allocations."""

import struct

import pytest
from tests.formats.formatfakes import granny_file

from annotoolbox.formats import grannyoodle
from annotoolbox.formats import grannyread as gr

SIZE_AT = gr.INFO_AT + 72 + 12  # the first section's decompressed size in the section table of ``granny_file``


@pytest.mark.parametrize("compress", [False, True])
def test_a_section_size_far_beyond_what_is_stored_is_the_readers_error(compress):
    data = bytearray(granny_file(compress=compress))
    struct.pack_into("<I", data, SIZE_AT, 0x7FFFFFFF)  # 2 GiB claimed for a few kilobytes
    with pytest.raises(gr.CGrannyError, match="states"):
        gr.CGrannyFile(bytes(data)).section(0)


def test_a_stored_section_may_still_be_padded_with_zeros_within_the_limit():
    data = bytearray(granny_file())
    stored = struct.unpack_from("<I", data, SIZE_AT - 4)[0]
    struct.pack_into("<I", data, SIZE_AT, stored + 100)
    assert gr.CGrannyFile(bytes(data)).section(0)[-100:] == bytes(100)


def test_an_oodle_section_without_data_is_the_compression_error_not_a_big_allocation():
    with pytest.raises(grannyoodle.CGrannyCompressionError, match="no Oodle1 data"):
        grannyoodle.decompress(b"", 0x7FFFFFFF, 0, 0)
    assert grannyoodle.decompress(b"", 0, 0, 0) == b""


def test_a_compressed_section_with_a_size_but_no_stored_data_is_refused_not_read_as_zeros():
    data = bytearray(granny_file(compress=True))
    struct.pack_into("<I", data, SIZE_AT - 4, 0)  # stored size 0, the size and the compression stay
    with pytest.raises(gr.CGrannyError, match="no Oodle1 data"):
        gr.CGrannyFile(bytes(data)).section(0)
    struct.pack_into("<I", data, SIZE_AT, 0)  # an empty section is honest
    assert gr.CGrannyFile(bytes(data)).section(0) == b""


def test_oodle_stops_outside_the_section_are_the_compression_error():
    with pytest.raises(grannyoodle.CGrannyCompressionError, match="stops"):
        grannyoodle.decompress(bytes(40), 10, 0, 1 << 30)


def test_an_inline_type_that_contains_itself_is_the_readers_error_not_a_recursion_error():
    file = gr.CGrannyFile(granny_file())
    again = gr.SMember(gr.INLINE, "Again", (0, 0), 0)
    file._m_types[(0, 0)] = [again]  # a type whose one member is itself, inline
    with pytest.raises(gr.CGrannyError, match="contains itself"):
        file.size_of([again])
    file._m_types[(0, 0)] = [gr.SMember(gr.INLINE, "Other", (0, 4), 0)]  # a chain that closes after two types
    file._m_types[(0, 4)] = [again]
    with pytest.raises(gr.CGrannyError, match="contains itself"):
        file.size_of([again])
    assert file._m_sizing == []  # the walk leaves nothing behind for the next call


def test_an_inline_type_nests_as_deep_as_the_files_do():
    file = gr.CGrannyFile(granny_file())
    leaf = gr.SMember(gr.REAL32, "Value", None, 0)
    file._m_types[(0, 0)] = [leaf]
    for step in range(1, 5):
        file._m_types[(0, step)] = [gr.SMember(gr.INLINE, "Inner", (0, step - 1), 0)]
    assert file.size_of([gr.SMember(gr.INLINE, "Outer", (0, 4), 0)]) == 4
