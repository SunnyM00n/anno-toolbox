"""The audio kinds of 2205's asset sheet: sounds, spoken texts, sound banks, music and videos."""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "audio"

KINDS = (
    kind("audio-sound", AREA, "a sound (a Wwise event of the sound tables)", "Audio"),
    kind("audio-text", AREA, "a spoken text and its text line", "AudioText"),
    kind("audio-text-pool", AREA, "a pool of spoken texts", "AudioTextPool"),
    kind(
        "audio-bank",
        AREA,
        "a sound bank and the list of the banks the game needs",
        "SoundBank",
        "GlobalSoundBankConfiguration",
    ),
    kind("audio-music", AREA, "a music playlist", "MusicPlaylist"),
    kind("audio-video", AREA, "a video", "Video"),
)
