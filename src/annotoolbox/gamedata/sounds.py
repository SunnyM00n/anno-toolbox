"""The older games' sound files as table rows, without a window: a ``sounddatabase.xml``'s sounds, lists and ambients,
a ``.snd`` timeline's placements and the game's database a timeline's ids belong to.

``database_rows(database)`` and ``timeline_rows(timeline, database)`` return the rows of the viewer's tables as
``(cells, sound id or None)``; ``database_of(files)`` reads the database off the game's files. The formats are in
docs/sounds.md.
"""

from __future__ import annotations

from ..formats import sndtimeline, sounddb
from ..infra.i18n import tr

SRow = tuple[list[str], int | None]  # the cells of a row, and the sound the row plays (None: no sound)


def file_of(database: sounddb.SSoundDb, sound: int) -> str:
    """The file a sound plays, or the text that says the database has no such sound."""
    found = database.sounds.get(sound)
    return found.filename if found else tr("viewer.not_database")


def database_of(files) -> sounddb.SSoundDb:
    """The game's database for a timeline's ids: the add-on's where the game has one, else the base game's."""
    for path in sorted(
        (file_path for file_path in files.m_paths if file_path.endswith("/sounddatabase.xml")), reverse=True
    ):
        try:
            return sounddb.read(files.read(path))
        except (ValueError, OSError):
            continue
    return sounddb.SSoundDb()


def sound_rows(database: sounddb.SSoundDb) -> list[SRow]:
    """One row per sound: id, file, kind, volume, simultaneous count, zoom range and group."""
    return [
        (
            [
                str(sound_id),
                sound.filename,
                tr(sounddb.TYPES.get(sound.number("SoundType"), "")),
                str(sound.number("MasterVolume")),
                str(sound.number("MaxCount")),
                f"{sound.number('MinDistance')}-{sound.number('MaxDistance')}",
                str(sound.number("SoundGroupID")),
            ],
            sound_id,
        )
        for sound_id, sound in database.sounds.items()
    ]


def list_rows(database: sounddb.SSoundDb) -> list[SRow]:
    """One row per member of a list the game draws from: list, event, sound, weight and file."""
    rows: list[SRow] = []
    for list_id, entry in database.lists.items():
        for event, members in entry.events.items():
            for sound_id, weight in members:
                event_text = "" if event == sounddb.NO_EVENT else str(event)
                rows.append(
                    ([str(list_id), event_text, str(sound_id), str(weight), file_of(database, sound_id)], sound_id)
                )
    return rows


def ambient_rows(database: sounddb.SSoundDb) -> list[SRow]:
    """One row per channel of an ambient: id, name, channel, pause range and members."""
    return [
        (
            [
                str(ambient_id),
                ambient.name,
                str(k),
                f"{channel.min_pause}-{channel.max_pause}",
                ", ".join(f"{sound} ({w})" for sound, w in channel.members),
            ],
            None,
        )
        for ambient_id, ambient in database.ambients.items()
        for k, channel in enumerate(ambient.channels)
    ]


def timeline_rows(timeline: sndtimeline.STimeline, database: sounddb.SSoundDb) -> list[SRow]:
    """One row per placement on a ``.snd`` timeline: sequence, length, start, sound and file (the database names it)."""
    rows: list[SRow] = []
    for seq in sorted(set(timeline.durations) | set(timeline.placements)):
        length = str(timeline.durations.get(seq, ""))
        for place in timeline.placements.get(seq) or [None]:
            start = "" if place is None else (tr("viewer.whole_sequence") if place.at_ms < 0 else str(place.at_ms))
            sound = "" if place is None else str(place.sound)
            file = file_of(database, place.sound) if place else ""
            rows.append(([str(seq), length, start, sound, file], place.sound if place else None))
    return rows


def speech_clip(path: str) -> str:
    """The clip a ``.sp`` envelope belongs to: the MP3 beside it."""
    return path[: -len(".sp")] + ".mp3"
