"""A Wwise bank's tables as the viewer shows them: its sounds, events and music tracks as rows (names from the bank's info
file, codec, embedded or streamed, the media file), with the clip of each row. No Qt.

``bank_tables(path, data, files)`` parses a bank and works out the rows (``files``: where its media are looked for); it
runs off a window's thread. ``clip_of`` says where one media id of a bank is and gives its clip.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..exporting import banks
from ..infra.i18n import tr


@dataclass
class SBankTables:
    """What the window's tables show of one bank, worked out off the window's thread (``bank_tables``)."""

    listing: banks.SBankListing
    info: banks.SBankInfo
    sound_rows: list[list[str]] = field(default_factory=list)
    sound_clips: list[tuple[str, bytes]] = field(default_factory=list)  # per sound row: (name, bytes or b"")
    events: list[int] = field(default_factory=list)  # the event ids in row order
    event_rows: list[list[str]] = field(default_factory=list)
    music_rows: list[list[str]] = field(default_factory=list)
    music_clips: list[tuple[str, bytes]] = field(default_factory=list)


def clip_of(listing, path: str, media: int, stream: str, bank_info, files) -> tuple[str, tuple[str, bytes]]:
    """(where the media is, (name, bytes or b"" to read the file)) of one media id of a bank."""
    streamed = banks.media_file(path, media, bank_info, files.exists) if stream != "embedded" else ""
    if streamed:  # the whole clip; a bank holds only its first part (the prefetch)
        return streamed, (streamed, b"")
    if media in listing.media:
        where = tr("viewer.bank_start_only") if stream != "embedded" else tr("viewer.in_the_bank")
        return where, (f"{media}.wem", listing.embedded(media))
    return tr("viewer.not_found"), ("", b"")


def bank_tables(path: str, data: bytes, files) -> SBankTables:
    """Parse a bank and work out the rows of its three tables (``files``: where its media are looked for)."""
    listing = banks.bank_listing(data)
    info = banks.read_info(path, files.exists, lambda file_path: files.read(file_path).decode("utf-8", "replace"))
    found = SBankTables(listing, info)
    for sound in listing.sounds:
        where, clip = clip_of(listing, path, sound.media, sound.stream, info, files)
        name = info.media.get(sound.media, ("", ""))[0]
        found.sound_rows.append([str(sound.id), name, sound.codec, f"{sound.media} ({sound.stream})", where])
        found.sound_clips.append(clip)
    for event in sorted(listing.events, key=lambda event_id: info.events.get(event_id, "~")):
        found.events.append(event)
        found.event_rows.append([str(event), info.events.get(event, ""), "", "", ""])
    for track in banks.music_tracks(listing):
        for media, stream in track.sources or ((0, ""),):
            where, clip = (
                clip_of(listing, path, media, stream, info, files)
                if media
                else (tr("viewer.no_source_read"), ("", b""))
            )
            seconds = f"{track.seconds:.1f}" if track.seconds else ""
            source = f"{media} ({stream})" if media else ""
            found.music_rows.append([str(track.id), str(track.segment or ""), seconds, source, where])
            found.music_clips.append(clip)
    return found
