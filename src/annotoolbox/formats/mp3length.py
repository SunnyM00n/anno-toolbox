"""The length of an MP3 file, by walking its frames (2070's speech lines are MP3).

``duration_ms`` skips an ID3v2 tag, adds up the samples of every frame it can read and stops at the first byte that is no
frame header; a file with no frame is 0 ms. Start there.
"""

from __future__ import annotations

# bitrates in kbit/s by (version, layer): MPEG1 L1, L2, L3, then MPEG2 and 2.5 L1, L2 and L3 (L2 and L3 share a row)
_RATES = {
    (1, 1): (0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448),
    (1, 2): (0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384),
    (1, 3): (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),
    (2, 1): (0, 32, 48, 56, 64, 80, 96, 112, 128, 144, 160, 176, 192, 224, 256),
    (2, 2): (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160),
}
_SAMPLE_RATES = {1: (44100, 48000, 32000), 2: (22050, 24000, 16000), 25: (11025, 12000, 8000)}
_VERSION = {3: 1, 2: 2, 0: 25}  # the header's version bits -> 1, 2 (MPEG2), 25 (MPEG2.5)
_LAYER = {3: 1, 2: 2, 1: 3}


def _frame(data: bytes, at: int) -> tuple[int, int] | None:
    """(bytes, samples) of the frame whose header starts at ``at``, or None where there is none."""
    if at + 4 > len(data) or data[at] != 0xFF or data[at + 1] & 0xE0 != 0xE0:
        return None
    version, layer = _VERSION.get(data[at + 1] >> 3 & 3), _LAYER.get(data[at + 1] >> 1 & 3)
    rate_index, sample_index, padding = data[at + 2] >> 4, data[at + 2] >> 2 & 3, data[at + 2] >> 1 & 1
    if version is None or layer is None or rate_index in (0, 15) or sample_index == 3:
        return None
    row = _RATES.get((1 if version == 1 else 2, layer if version == 1 or layer == 1 else 2))
    if row is None:
        return None
    bitrate, sample_rate = row[rate_index] * 1000, _SAMPLE_RATES[version][sample_index]
    if layer == 1:
        return (12 * bitrate // sample_rate + padding) * 4, 384
    samples = 1152 if version == 1 or layer == 2 else 576
    return samples // 8 * bitrate // sample_rate + padding, samples


def duration_ms(data: bytes) -> int:
    """The length of the MP3 in ``data`` in milliseconds, 0 when it holds no frame."""
    at = 0
    if data[:3] == b"ID3" and len(data) >= 10:
        at = 10 + (data[6] << 21 | data[7] << 14 | data[8] << 7 | data[9])
    total, rate = 0, 0
    while (found := _frame(data, at)) is not None and found[0] > 4:
        size, samples = found
        rate = _SAMPLE_RATES[_VERSION[data[at + 1] >> 3 & 3]][data[at + 2] >> 2 & 3]
        total += samples
        at += size
    return round(total * 1000 / rate) if rate else 0
