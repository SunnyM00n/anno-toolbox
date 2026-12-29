"""What the sound editor does to a document, without Qt: the clip a Sound plays, the numbers of its form, the edit a
picked file or a typed list makes, and the older games' edits and clip jobs.

The windows (``soundwindow``, ``oldpanel``) read their widgets, call these functions and show the answer. A
bank's edit comes back as ``(name, arguments)`` for ``CBankDoc.do``; the older games' jobs as ``SOldJob``. Tests:
``tests/soundedit/test_soundedits.py``. docs/apps/sound-editor.md is the user's guide.
"""

from __future__ import annotations

import hashlib
import struct
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..exporting import banks, clipcodec
from ..exporting import sounds as export
from ..formats import bnkgraph, bnkmusic, sounddb
from ..infra.i18n import N_, tr
from . import audioedits, nodebase, olddoc, waveform
from .bankdoc import CBankDoc
from .registry import CEditError

WAVE_BINS = 1000  # columns of peaks kept per clip; the view picks from them
MEDIA_ERRORS = (OSError, ValueError, KeyError, IndexError, struct.error)  # a clip that does not read
GROUP_POINT_WIDTH = 9  # the curve shape a new switch group's point gets (docs/apps/sound-editor.md "Groups")
NUMBERS = (  # (field, label, lowest, highest): the boxes of the older games' form
    ("MasterVolume", N_("sound.volume_0_100"), 0, 100), ("MaxCount", N_("sound.most_once"), 0, 1000),
    ("MinDistance", N_("sound.full_volume_up_zoom"), 0, 100), ("MaxDistance", N_("sound.silent_zoom"), 0, 100),
    ("Prio", N_("sound.priority"), 0, 100), ("RandomPitch", N_("sound.random_pitch_percent"), -100, 100),
    ("SoundFlags", N_("ui.flags"), 0, 255), ("XZDistanceFactor", N_("sound.horizontal_reach_percent"), 0, 10000),
    ("SoundGroupID", N_("sound.sound_group_1_none"), -1, 100000),
)  # fmt: skip


# the clip a Sound plays
def media_of(doc: CBankDoc | None, tree, obj_id: int) -> bytes | None:
    """The clip of a sound or the first source of a music track: an edit's, the bank's, the loose file's."""
    if doc is None or not obj_id:
        return None
    node = doc.graph.get(obj_id)
    media = node.source.media if node is not None and node.source is not None else None
    if media is None and doc.hirc_object(obj_id).type == bnkmusic.MUSIC_TRACK:
        media = track_media(doc, obj_id)
    if media is None:
        return None
    if media in doc.m_loose:
        return doc.m_loose[media].data
    if (data := doc.media(media)) is not None and not (node and node.source and node.source.stream):
        return data
    if tree is None:
        return doc.media(media)
    found = banks.media_file(doc.m_path, media, doc.m_bank_info, tree.exists)
    return tree.read(found) if found else doc.media(media)


def track_media(doc: CBankDoc, track: int) -> int:
    """The media id of the first source of a music track."""
    return bnkmusic.parse_track(doc.hirc_object(track)).m_sources[0].source_id & 0xFFFFFFFF


def wave_of(
    get_media: Callable[[], bytes | None], kept: dict[str, waveform.SShape]
) -> tuple[str, waveform.SShape] | str:
    """The shape of the clip ``get_media`` gives, with its hash (a shape in ``kept`` is not decoded again), or the
    sentence that says why there is none."""
    try:
        data = get_media()
    except MEDIA_ERRORS:
        data = None
    if not data:
        return tr("common.no_clip_picked")
    key = hashlib.sha1(data).hexdigest()
    try:
        return key, kept.get(key) or waveform.shape(data, WAVE_BINS)
    except clipcodec.CClipError as exc:
        return str(exc)


def clip_wem(path: str, codec: str, version: int) -> bytes:
    """The file at ``path`` made into a ``.wem`` in ``codec``; ``OSError`` or ``CClipError`` says why not."""
    clip = clipcodec.read_clip(Path(path).read_bytes(), path)
    return clipcodec.encode(clip, codec, version)


# the numbers of the form
def prop_values(doc: CBankDoc, obj_id: int) -> tuple[float, float, float, float] | None:
    """(volume, pitch, lowest and highest random pitch) of an object, or None when it has no property block."""
    try:
        block = nodebase.read_props(doc.hirc_object(obj_id), doc.m_version)
    except (nodebase.CPropError, CEditError):
        return None
    pitch = nodebase.prop_id(doc.m_version, "pitch")
    span = block.range(pitch) or (0.0, 0.0)
    return block.float(nodebase.prop_id(doc.m_version, "volume")), block.float(pitch), span[0], span[1]


def changed_props(
    version: int, values: tuple[float, float, float, float], shown: tuple[float, float, float, float]
) -> tuple[dict[int, float | None], dict[int, tuple[float, float] | None]]:
    """The properties and ranges to write: only the boxes that differ from ``shown`` (what the boxes made of the
    file's numbers), so a value the form clamped or rounded stays as the file has it. A zero removes the property."""
    pitch = nodebase.prop_id(version, "pitch")
    volume, pitch_value, lo, hi = values
    was_volume, was_pitch, was_lo, was_hi = shown
    props: dict[int, float | None] = {}
    ranges: dict[int, tuple[float, float] | None] = {}
    if volume != was_volume:
        props[nodebase.prop_id(version, "volume")] = volume or None
    if pitch_value != was_pitch:
        props[pitch] = pitch_value or None
    if (lo, hi) != (was_lo, was_hi):
        ranges[pitch] = (lo, hi) if (lo, hi) != (0.0, 0.0) else None
    return props, ranges


def playlist_entries(text: str) -> list[tuple[int, ...]]:
    """``child:weight, child:weight`` as entries; ``ValueError`` when a part is not numbers."""
    return [tuple(int(x) for x in part.split(":")) for part in text.split(",") if part.strip()]


def group_points(entries: list[str]) -> list[tuple[float, str, int]]:
    """``value:label`` rows of a switch group's game parameter as points; ``ValueError`` when one is not."""
    return [(float(x), label.strip(), GROUP_POINT_WIDTH) for x, label in (row.split(":") for row in entries)]


# the edits a picked clip makes
def replace_edit(doc: CBankDoc, obj_id: int, wem: bytes, fit: str) -> tuple[str, dict]:
    """The edit that gives the picked Sound (or music track, fitted by ``fit``) the clip ``wem``; ``CEditError``."""
    node = doc.graph.get(obj_id)
    if node is not None and node.source is not None:
        return "replace_audio", {"sound": obj_id, "wem": wem, "media": audioedits.plan_media(doc, obj_id)}
    return "replace_track_audio", {
        "track": obj_id, "index": 0, "wem": wem, "media": track_media(doc, obj_id), "markers": fit,
    }  # fmt: skip


def add_sound_parent(doc: CBankDoc, obj_id: int) -> tuple[int, bnkgraph.SNode | None]:
    """(the container a new Sound goes into, a Sound of it to copy the settings from or None): the picked object, or
    the picked Sound's parent."""
    node = doc.graph.get(obj_id)
    parent = obj_id if node is not None and node.type != bnkgraph.SOUND else (node.parent if node else 0)
    template = next(
        (s for s in doc.graph.values() if s.source is not None and (s.parent == parent or not parent)), None
    )
    return parent, template


def add_sound_edit(doc: CBankDoc, name: str, parent: int, template: bnkgraph.SNode, wem: bytes) -> tuple[str, dict]:
    """The edit that adds a Sound named ``name`` below ``parent``, copied from ``template``, playing ``wem``."""
    switch = doc.graph[parent].switch if parent in doc.graph else None
    value = next(iter(switch.branches), None) if switch is not None else None
    return "add_sound", {
        "sound": doc.new_id(name), "template": template.id, "parent": parent, "wem": wem,
        "media": doc.new_id(name + ".wem"), "value": value,
    }  # fmt: skip


# the older games
@dataclass(frozen=True)
class SOldJob:
    """A clip edit of the older games in two steps: ``work`` (ffmpeg may run) goes off the window's thread and reads
    no document; ``apply(result)`` then makes the edit on the thread that owns the document. ``name`` is what the
    status line names (a path or a sound id)."""

    name: str
    work: Callable[[], Any]
    apply: Callable[[Any], object]


def changed_fields(
    doc: olddoc.COldSoundDoc, sid: int, boxes: dict[str, int], type_number: object, filename: str
) -> dict[str, object]:
    """The fields of sound ``sid`` the form changed: a box that differs from what it could hold of the file's number,
    the type, the file name. Empty when nothing changed."""
    sound = doc.db.sounds[sid]
    limits = {field: (lo, hi) for field, _label, lo, hi in NUMBERS}
    values: dict[str, object] = {
        field: value
        for field, value in boxes.items()
        if value != max(limits[field][0], min(limits[field][1], sound.number(field)))
    }
    if type_number != sound.number("SoundType"):
        values["SoundType"] = type_number
    if filename.strip().replace("\\", "/") != sound.filename:
        values["Filename"] = filename.strip()
    return values


def weight_rows(cells: list[list[str]]) -> list[tuple[int, int, int]]:
    """(list, event, weight) of every row of the members table; ``ValueError`` when a cell is not a number."""
    return [(int(lid), int(event) if event else sounddb.NO_EVENT, int(weight)) for lid, event, weight in cells]


def apply_weights(doc: olddoc.COldSoundDoc, sid: int, rows: list[tuple[int, int, int]]) -> None:
    """Set the weight of sound ``sid`` in each list row whose number differs (several undo steps)."""
    for lid, event, new in rows:
        old = next((weight for sound_id, weight in doc.db.lists[lid].events[event] if sound_id == sid), None)
        if old is not None and new != old:
            doc.set_weight(lid, sid, new, event)


def new_sound_path(beside: str, suffix: str, taken: set[str]) -> str:
    """A free ``new_sound`` path next to the file ``beside`` (the folder of the sound that was picked)."""
    folder = beside.rsplit("/", 1)[0] + "/" if "/" in beside else ""
    stem = f"{folder}new_sound"
    return next(
        candidate
        for candidate in (f"{stem}{suffix}", *(f"{stem}{k}{suffix}" for k in range(2, 10_000)))
        if candidate not in taken
    )


def replace_clip_job(doc: olddoc.COldSoundDoc, sid: int, clip: bytes, suffix: str) -> SOldJob:
    """Sound ``sid`` plays ``clip`` (a file of ``suffix``); ``COldEditError`` when the database cannot take it."""
    target = doc.target_of(sid, suffix)  # the one read of the document, here: the work only converts bytes
    return SOldJob(
        target, lambda: olddoc.convert_clip(target, clip, suffix), lambda data: doc.put_clip(sid, target, data)
    )


def replace_speech_job(doc: olddoc.COldSoundDoc, line: str, clip: bytes, suffix: str) -> SOldJob:
    """The spoken line ``line`` (an MP3 path) says ``clip``; the job's result is its two files."""
    return SOldJob(
        line, lambda: olddoc.convert_speech(line, clip, suffix), lambda files: doc.put_files("replace_speech", files)
    )


def add_sound_job(doc: olddoc.COldSoundDoc, sid: int | None, beside_name: str, clip: bytes, suffix: str) -> SOldJob:
    """A new sound playing ``clip`` next to the file of sound ``sid`` (else next to ``beside_name``), copied from it."""
    beside = doc.db.sounds[sid].filename if sid is not None else beside_name
    taken = {sound.filename for sound in doc.db.sounds.values()} | set(doc.clips)
    name = new_sound_path(beside, ".mp3" if suffix == ".mp3" else ".wav", taken)

    def convert() -> bytes:
        if suffix in (".wav", ".mp3"):
            return clip
        try:
            return export.to_wav(clip, suffix)
        except (export.CToolMissing, ValueError) as exc:
            raise olddoc.COldEditError(str(exc)) from exc

    return SOldJob(name, convert, lambda data: doc.add_sound(name, data, sid))


def job_error(result: object) -> str | None:
    """The sentence to say when a job's ``work`` returned an error instead of a result, else None."""
    if isinstance(result, olddoc.COldEditError):
        return tr("sound.cannot_error", error=result)
    if isinstance(result, Exception):
        return str(result)
    return None
