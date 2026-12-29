"""``formats.errors``: every reader's own error is a ``CFormatError``, and a cut or foreign file raises that error
instead of ``struct.error``, ``IndexError``, ``EOFError`` or ``UnicodeDecodeError``."""

from __future__ import annotations

import pytest

from annotoolbox.formats import (
    bnk,
    errors,
    leb128,
    phoenix,
    phoenixread,
    rdmbanner,
    rdp117,
    riff,
    savegame2070,
    spenvelope,
    wemadpcm,
)


def test_a_reader_error_is_a_format_error_and_a_value_error():
    for error in (
        bnk.CBnkError,
        rdp117.CRdpError,
        riff.CRiffError,
        spenvelope.CEnvelopeError,
        wemadpcm.CWemAdpcmError,
        rdmbanner.CBannerError,
        phoenix.CPhoenixError,
        leb128.CLeb128Error,
        savegame2070.CSave2070Error,
    ):
        assert issubclass(error, errors.CFormatError) and issubclass(error, ValueError)


def test_the_guard_wraps_raw_errors_and_lets_the_readers_own_error_through():
    @errors.reads_records(riff.CRiffError)
    def cut(raw: bytes) -> int:
        return raw[5]

    @errors.reads_records(riff.CRiffError)
    def own() -> None:
        raise bnk.CBnkError("another reader's error stays as it is")

    with pytest.raises(riff.CRiffError):
        cut(b"ab")
    with pytest.raises(bnk.CBnkError):
        own()


def test_the_guard_wraps_a_generator_as_it_walks():
    @errors.reads_records(riff.CRiffError)
    def walk(raw: bytes):
        yield raw[0]
        yield raw[3]

    walker = walk(b"abc")
    assert next(walker) == ord("a")
    with pytest.raises(riff.CRiffError):
        next(walker)


def test_a_cut_leb128_number_is_the_formats_error_and_still_an_index_error():
    with pytest.raises(leb128.CLeb128Error) as cut:
        leb128.decode(b"\x80\x80")
    assert isinstance(cut.value, IndexError)
    with pytest.raises(leb128.CLeb128Error):
        leb128.decode(b"\xff" * 12)


def test_a_cut_phoenix_file_is_the_formats_error_and_still_an_eof_error():
    with pytest.raises(phoenix.CPhoenixError) as cut:
        phoenixread.CDecoder({}, b"PHX").header()
    assert isinstance(cut.value, EOFError)


def test_a_phoenix_string_that_is_cut_or_not_utf8_is_the_formats_error():
    with pytest.raises(phoenix.CPhoenixError):
        phoenix.decode_string(b"\x80")
    with pytest.raises(phoenix.CPhoenixError):
        phoenix.decode_string(b"\x02\x01\xff\xfe")


def test_a_save_part_shorter_than_its_header_is_the_savegames_error():
    with pytest.raises(savegame2070.CSave2070Error):
        savegame2070.unpack(b"ZZZZ\x01")


def test_a_riff_that_is_none_raises_the_riff_error():
    with pytest.raises(riff.CRiffError):
        riff.chunks(b"OggS" + bytes(40))
