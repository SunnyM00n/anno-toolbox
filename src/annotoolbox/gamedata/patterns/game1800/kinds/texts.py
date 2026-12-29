"""The text and sound kinds of 1800's asset sheet: texts are assets, so are the audio lines, the help topics and the
sound configuration (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "texts"

KINDS = (
    kind(
        "text-line",
        AREA,
        "a line of text, a pool of lines, a line without a translation",
        "Text",
        "TextPool",
        "NoLocaText",
        "TextSourceFormatting",
    ),
    kind(
        "audio-line", AREA, "an audio line, its text and the spots a sound plays at", "Audio", "AudioText", "AudioSpots"
    ),
    kind(
        "sound-config",
        AREA,
        "a sound bank, a trigger and the sound configuration of the game, a session, the meta game, the music and the interface",
        "SoundBank",
        "WwiseTrigger",
        "SessionSoundConfig",
        "GlobalSoundBankConfiguration",
        "GlobalSoundEventConfig",
        "MetaSoundConfig",
        "MusicSoundConfig",
        "UISoundConfig",
        "VisualSoundEmitter",
        "Video",
    ),
    kind(
        "help-topic",
        AREA,
        "an info tip and a help topic",
        "InfoTip",
        "InfoTipBalancing",
        "StaticHelpTopic",
        "StaticHelpConfig",
    ),
    kind(
        "error-message", AREA, "an error the game shows", "CriticalError", "NonCriticalError", "ErrorMessageBalancing"
    ),
)
