"""``wwvorbis.parse_wem`` on cut and damaged files: the readers' own error, never a ``struct.error``. These need no
encoder, so they run without ffmpeg (the encoder's tests are in ``test_wwvorbis``)."""

import struct

import pytest

from annotoolbox.formats import wwvorbis


def _wem(fmt: bytes, data: bytes) -> bytes:
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


def _format_chunk(setup_at: int, audio_at: int) -> bytes:
    vorb = struct.pack("<6I", 1000, 0, 0, 0, setup_at, audio_at).ljust(wwvorbis.VORB_SIZE, b"\0")
    return struct.pack("<HHIIHHHHI", wwvorbis.FMT_TAG, 1, 48000, 6000, 0, 0, 0x30, 0, 4) + vorb


@pytest.mark.parametrize("size", [0, 4, 8, 30])
def test_a_format_chunk_cut_short_is_the_readers_error_not_a_struct_error(size):
    with pytest.raises(wwvorbis.CWemError, match="0x42-byte form"):
        wwvorbis.parse_wem(_wem(bytes(size), bytes(10)))


def test_a_setup_packet_past_the_audio_data_is_the_readers_error_not_a_struct_error():
    with pytest.raises(wwvorbis.CWemError, match="setup packet"):
        wwvorbis.parse_wem(_wem(_format_chunk(setup_at=500, audio_at=0), bytes(10)))
    parsed = wwvorbis.parse_wem(_wem(_format_chunk(setup_at=0, audio_at=4), struct.pack("<H", 2) + bytes(2)))
    assert parsed.setup == bytes(2) and parsed.packets == []


def test_a_prefetch_of_a_file_cut_inside_its_packets_ends_at_the_file():
    cut = _wem(_format_chunk(setup_at=0, audio_at=4), struct.pack("<H", 2) + bytes(2) + struct.pack("<H", 500))
    assert wwvorbis.prefetch_size(cut, 100) == len(cut)  # the packet size reaches past the end: no struct error
