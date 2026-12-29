"""The audio system of 2205's reference sheet: the sounds, the spoken texts, the sound banks, the music and the videos.

Every other system names its sounds by link; a flat shape (docs/system-patterns-2205.md, "What no system covers yet").
Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "audio",
        "audio",
        "The sounds, the spoken texts, the sound banks, the music playlists and the videos",
        features=(
            SSelector("Audio"),
            SSelector("AudioText"),
            SSelector("AudioTextPool"),
            SSelector("SoundBank"),
            SSelector("GlobalSoundBankConfiguration"),
            SSelector("MusicPlaylist"),
            SSelector("Video"),
        ),
        kinds=("audio-sound", "audio-text", "audio-text-pool", "audio-bank", "audio-music", "audio-video"),
        facts=(
            "A sound (Audio, 6,944) is an asset that names a sound event; a spoken text (AudioText, 6,317) pairs a text"
            " line with its speech type (Idle, Movie or Story) and its version (a content pack), and a pool of them"
            " (AudioTextPool, 729) is what a speaker picks from.",
            "The banks are 87 sound banks and one global configuration that lists the banks the game requires; the music"
            " is 13 playlists and the videos are 16 assets.",
            "Which sound plays on which event is named by the other systems' sound emitters and notifications, not by"
            " these assets.",
        ),
    ),
)
