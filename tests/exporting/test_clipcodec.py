"""The clip codec: a WAV read as 16-bit samples, a clip encoded as a Wwise PCM or ADPCM file, what Vorbis needs."""

from __future__ import annotations

import array
import math
import re
import struct
import sys

import pytest
from tests.formats.formatfakes import NEW_BANK as NEW
from tests.soundedit.soundeditfakes import BANK_VERSIONS as VERSIONS

from annotoolbox.exporting import banks, clipcodec
from annotoolbox.formats import bnk, wemadpcm
from annotoolbox.infra.i18n import tr


def wav(samples: list[int], rate: int = 44100, channels: int = 1, bits: int = 16) -> bytes:
    if bits == 16:
        data = struct.pack(f"<{len(samples)}h", *samples)
    else:  # 24 bit
        data = b"".join(struct.pack("<i", s << 8)[:3] for s in samples)
    fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * channels * bits // 8, channels * bits // 8, bits)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


@pytest.mark.parametrize("decoders", [True, False])
def test_wav_clips_of_16_and_24_bits_are_read_as_16_bit_samples(monkeypatch, decoders):
    if not decoders:  # the channel count is the reason whether or not ffmpeg or miniaudio is installed
        monkeypatch.setattr(clipcodec, "find_tool", lambda name: None)
        monkeypatch.setitem(sys.modules, "miniaudio", None)
    clip = clipcodec.read_clip(wav([0, 1000, -1000, 32767]), "a.wav")
    assert clip.samples.tolist() == [0, 1000, -1000, 32767] and (clip.rate, clip.channels) == (44100, 1)
    assert clipcodec.read_clip(wav([0, 1000, -1000], bits=24), "b.wav").samples.tolist() == [0, 1000, -1000]
    with pytest.raises(clipcodec.CClipError, match="channels"):
        clipcodec.read_clip(wav([0] * 6, channels=3), "c.wav")


def test_pcm_and_adpcm_clips_decode_to_what_they_were_made_from():
    pcm = array.array("h", [round(8000 * math.sin(i / 9)) for i in range(640)])
    clip = clipcodec.SClip(pcm, 32000, 1)
    assert bnk.read_pcm_wem(clipcodec.encode(clip, "pcm", NEW))[0] == pcm
    adpcm = clipcodec.encode(clip, "adpcm", 112)
    assert banks.wave_info(adpcm)["format"] == "ADPCM" and banks.wave_info(adpcm)["seconds"] == pytest.approx(
        640 / 32000
    )
    decoded, rate, channels = wemadpcm.read(adpcm)
    assert (rate, channels, len(decoded)) == (32000, 1, 640)
    assert (
        max(abs(int(a) - int(b)) for a, b in zip(decoded[16:], pcm[16:], strict=True)) < 700
    )  # the step has grown by then
    stereo = clipcodec.SClip(array.array("h", [0, 100] * 128), 44100, 2)
    assert wemadpcm.read(clipcodec.encode(stereo, "adpcm", NEW))[2] == 2


def test_wwise_vorbis_availability_names_what_is_missing_and_codecs_are_checked(monkeypatch):
    for version in VERSIONS:
        assert clipcodec.availability(version)["pcm"] == "" == clipcodec.availability(version)["adpcm"]
    monkeypatch.setattr(clipcodec, "find_tool", lambda name: None)
    for version in VERSIONS:  # the layout is known in all three: what is missing is the tool
        assert tr("sound.ffmpeg_not_installed_put_path") in clipcodec.availability(version)["vorbis"]
    with pytest.raises(
        clipcodec.CClipError,
        match=re.escape(tr("sound.codec_cannot_written_missing", codec="vorbis", missing="\0").split("\0")[0]),
    ):
        clipcodec.encode(clipcodec.SClip(array.array("h", [0] * 10), 48000, 1), "vorbis", 135)
    with pytest.raises(
        clipcodec.CClipError, match=re.escape(tr("sound.no_codec_value", codec="\0", value="\0").split("\0")[0])
    ):
        clipcodec.encode(clipcodec.SClip(array.array("h", [0]), 48000, 1), "mp3", NEW)


def test_a_clip_is_cut_to_whole_frames_and_refuses_samples_that_are_not_numbers():
    stereo = struct.pack("<4h", 1, 2, 3, 4) + b"\x05\x00"  # a cut last frame
    assert list(clipcodec._to_16(stereo, 1, 16, 2)) == [1, 2, 3, 4]
    bad = array.array("f", [0.5, float("nan")]).tobytes()
    with pytest.raises(clipcodec.CClipError):
        clipcodec._to_16(bad, 3, 32, 1)


def test_a_file_that_is_no_wav_and_no_decoder_reads_it_raises_the_codecs_own_error(monkeypatch):
    monkeypatch.setattr(clipcodec, "find_tool", lambda name: None)
    monkeypatch.setitem(sys.modules, "miniaudio", None)
    with pytest.raises(clipcodec.CClipError):
        clipcodec.read_clip(b"not audio at all", "x.mp3")
    with pytest.raises(clipcodec.CClipError):
        clipcodec.read_wem(b"")
