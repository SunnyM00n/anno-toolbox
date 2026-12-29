"""The length of an MP3 by its frames (formats/mp3length; synthetic frames)."""

from __future__ import annotations

from annotoolbox.formats import mp3length


def _layer3_frame(padding: int = 0) -> bytes:
    # MPEG1 layer III, 128 kbit/s, 44.1 kHz: 417 bytes (418 padded), 1152 samples
    return bytes([0xFF, 0xFB, 0x90 | padding << 1, 0x00]) + bytes(417 - 4 + padding)


def test_the_frames_add_up_to_the_length():
    data = _layer3_frame() * 100
    assert mp3length.duration_ms(data) == round(100 * 1152 * 1000 / 44100)


def test_an_id3_tag_is_skipped_and_garbage_after_the_last_frame_is_ignored():
    tag = b"ID3" + bytes([4, 0, 0, 0, 0, 0, 5]) + bytes(5)  # a 5-byte tag body
    data = tag + _layer3_frame() * 10 + bytes(7)
    assert mp3length.duration_ms(data) == round(10 * 1152 * 1000 / 44100)


def test_a_file_with_no_frame_is_0_ms():
    assert mp3length.duration_ms(b"") == 0 and mp3length.duration_ms(bytes(50)) == 0


def test_a_mpeg2_layer3_frame_holds_576_samples():
    frame = bytes([0xFF, 0xF3, 0x80, 0x00]) + bytes(72 * 64000 // 22050 - 4)  # 64 kbit/s, 22.05 kHz
    assert mp3length.duration_ms(frame * 20) == round(20 * 576 * 1000 / 22050)
