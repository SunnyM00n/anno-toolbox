"""The sound editor's actions on a document, with no window: the clip a Sound plays, the form's numbers, the edit a
picked clip makes, and the older games' edits and clip jobs."""

from __future__ import annotations

import re
import sys

import pytest
from tests.formats.formatfakes import NEW_BANK as NEW
from tests.formats.formatfakes import OLD_BANK as OLD
from tests.sound.soundfakes import DB, tree_of
from tests.sound.soundfakes import wav_bytes as wav
from tests.soundedit.soundeditfakes import doc_of, wem

from annotoolbox.exporting import clipcodec
from annotoolbox.formats import bnk, sounddb
from annotoolbox.infra.i18n import tr
from annotoolbox.soundedit import nodebase, olddoc, soundedits, waveform

NO_CLIP = tr("common.no_clip_picked")


# the clip a Sound plays
def test_the_clip_of_a_sound_is_the_banks_and_nothing_is_the_answer_for_no_object():
    doc = doc_of(NEW)
    assert soundedits.media_of(doc, None, 11) == wem(11)
    assert soundedits.media_of(doc, None, 0) is None and soundedits.media_of(None, None, 11) is None
    assert soundedits.media_of(doc, None, 20) is None  # a container has no source


def test_a_streamed_clip_is_read_from_where_the_tree_has_it():
    doc = doc_of(OLD)  # the oldest banks keep the audio outside the bank
    assert soundedits.media_of(doc, None, 11) is None
    doc.do("replace_audio", sound=11, wem=wem(8, 300), media=1100)
    assert soundedits.media_of(doc, None, 11) == wem(8, 300)  # an edit's clip is the loose one


def test_a_waveform_is_decoded_once_per_clip_and_every_failure_is_a_sentence():
    data = wem(3, 200)
    found = soundedits.wave_of(lambda: data, {})
    assert isinstance(found, tuple) and isinstance(found[1], waveform.SShape)
    key, shape = found
    marker = object()
    assert soundedits.wave_of(lambda: data, {key: marker}) == (key, marker)  # a shape drawn lately is kept
    assert soundedits.wave_of(lambda: None, {}) == NO_CLIP

    def unreadable() -> bytes:
        raise KeyError("media")

    assert soundedits.wave_of(unreadable, {}) == NO_CLIP
    assert isinstance(soundedits.wave_of(lambda: b"not a wem", {}), str)


def test_a_picked_file_becomes_a_wem_and_a_bad_one_raises_the_codecs_error(tmp_path, monkeypatch):
    monkeypatch.setattr(clipcodec, "find_tool", lambda name: None)
    monkeypatch.setitem(sys.modules, "miniaudio", None)
    good, bad = tmp_path / "a.wav", tmp_path / "b.ogg"
    good.write_bytes(wav(0.05))
    bad.write_bytes(b"not audio")
    made = soundedits.clip_wem(str(good), "pcm", NEW)
    assert bnk.read_pcm_wem(made)[1] == 8000
    with pytest.raises(clipcodec.CClipError):
        soundedits.clip_wem(str(bad), "pcm", NEW)
    with pytest.raises(OSError):
        soundedits.clip_wem(str(tmp_path / "gone.wav"), "pcm", NEW)
    with pytest.raises(
        clipcodec.CClipError, match=re.escape(tr("sound.no_codec_value", codec="'mp3'", value="\0").split("\0")[0])
    ):
        soundedits.clip_wem(str(good), "mp3", NEW)


# the form's numbers
def test_the_form_reads_an_objects_numbers_and_an_object_without_a_block_gives_none():
    doc = doc_of(NEW)
    pitch, volume = nodebase.prop_id(NEW, "pitch"), nodebase.prop_id(NEW, "volume")
    doc.do("set_props", id=11, props={volume: -6.0, pitch: 150.0}, ranges={pitch: (-50.0, 50.0)})
    assert soundedits.prop_values(doc, 11) == (-6.0, 150.0, -50.0, 50.0)
    assert soundedits.prop_values(doc, 12) == (0.0, 0.0, 0.0, 0.0)
    assert soundedits.prop_values(doc, 999) is None  # no such object: the registry's refusal, not an exception


def test_only_the_boxes_that_changed_are_written_and_a_zero_removes_a_property():
    shown = (-6.0, 150.0, -50.0, 50.0)
    volume, pitch = nodebase.prop_id(NEW, "volume"), nodebase.prop_id(NEW, "pitch")
    assert soundedits.changed_props(NEW, shown, shown) == ({}, {})
    props, ranges = soundedits.changed_props(NEW, (-3.0, 150.0, -50.0, 50.0), shown)
    assert props == {volume: -3.0} and ranges == {}
    props, ranges = soundedits.changed_props(NEW, (0.0, 0.0, 0.0, 0.0), shown)
    assert props == {volume: None, pitch: None} and ranges == {pitch: None}
    assert soundedits.changed_props(NEW, shown, (0.0,) * 4)[1] == {pitch: (-50.0, 50.0)}


def test_a_playlist_and_the_points_of_a_group_are_read_and_refused_when_not_numbers():
    assert (
        soundedits.playlist_entries("11:50, 12:70,, ") == [(11, 50), (12, 70)] and soundedits.playlist_entries("") == []
    )
    with pytest.raises(ValueError):
        soundedits.playlist_entries("11:fifty")
    assert soundedits.group_points(["0.5: low", "1:high"]) == [(0.5, "low", 9), (1.0, "high", 9)]
    with pytest.raises(ValueError):
        soundedits.group_points(["low"])


# the edits a picked clip makes
def test_a_picked_clip_replaces_the_audio_of_a_sound_through_an_edit_the_document_takes():
    doc = doc_of(NEW)
    name, args = soundedits.replace_edit(doc, 11, wem(7), "unused")
    assert name == "replace_audio" and args["sound"] == 11 and args["wem"] == wem(7)
    doc.do(name, **args)
    assert doc.media(args["media"]) == wem(7)


def test_a_pick_without_a_source_goes_to_the_music_track_path(monkeypatch):
    doc = doc_of(NEW)
    monkeypatch.setattr(soundedits, "track_media", lambda _doc, track: 4242)
    name, args = soundedits.replace_edit(doc, 20, wem(7), "stretch")
    assert name == "replace_track_audio" and args == {
        "track": 20, "index": 0, "wem": wem(7), "media": 4242, "markers": "stretch",
    }  # fmt: skip


def test_a_new_sound_goes_into_the_picked_container_or_beside_the_picked_sound():
    doc = doc_of(NEW)
    parent, template = soundedits.add_sound_parent(doc, 20)
    assert parent == 20 and template.parent == 20
    assert soundedits.add_sound_parent(doc, 11)[0] == 20  # a Sound: its own container
    assert soundedits.add_sound_parent(doc, 0)[0] == 0 and soundedits.add_sound_parent(doc, 0)[1] is not None
    assert soundedits.add_sound_parent(doc, 40)[0] == 40  # the actor-mixer: its Sound is the template


def test_the_edit_of_a_new_sound_is_taken_by_the_document_and_a_switch_gives_its_first_value():
    doc = doc_of(NEW)
    parent, template = soundedits.add_sound_parent(doc, 20)
    name, args = soundedits.add_sound_edit(doc, "boom", parent, template, wem(5))
    assert name == "add_sound" and args["value"] is None and args["template"] == template.id
    doc.do(name, **args)
    assert doc.graph[args["sound"]].parent == 20
    parent, template = soundedits.add_sound_parent(doc, 30)
    _name, switched = soundedits.add_sound_edit(doc, "bang", parent, template, wem(5))
    assert switched["value"] == next(iter(doc.graph[30].switch.branches))


# the older games
@pytest.fixture
def old():
    files = {"data/sound/sounddatabase.xml": DB, "data/sound/a.wav": wav(0.1), "data/sound/music/b.mp3": b"ID3x"}
    return olddoc.COldSoundDoc(tree_of(files), "data/sound/sounddatabase.xml")


def boxes_of(doc, sid):
    return {field: doc.db.sounds[sid].number(field) for field, *_rest in soundedits.NUMBERS}


def test_the_older_form_gives_only_what_the_person_changed(old):
    boxes, kind = boxes_of(old, 1), old.db.sounds[1].number("SoundType")
    assert soundedits.changed_fields(old, 1, boxes, kind, "data\\sound\\a.wav ") == {}  # the same file, spelled alike
    assert soundedits.changed_fields(old, 1, {**boxes, "MasterVolume": 10}, kind, "data/sound/a.wav") == {
        "MasterVolume": 10
    }
    got = soundedits.changed_fields(old, 1, boxes, 4, "data/sound/other.wav")
    assert got == {"SoundType": 4, "Filename": "data/sound/other.wav"}


def test_a_number_the_box_could_not_hold_is_not_written_back(old):
    old.set_fields(1, MasterVolume=250)  # more than the box holds: it shows 100
    boxes = {**boxes_of(old, 1), "MasterVolume": 100}
    assert "MasterVolume" not in soundedits.changed_fields(
        old, 1, boxes, old.db.sounds[1].number("SoundType"), "data/sound/a.wav"
    )


def test_weights_are_read_whole_and_only_the_rows_that_differ_are_edited(old):
    with pytest.raises(ValueError):
        soundedits.weight_rows([["40", "4", "ten"]])
    assert soundedits.weight_rows([["40", "4", "7"], ["41", "", "1"]]) == [(40, 4, 7), (41, sounddb.NO_EVENT, 1)]
    soundedits.apply_weights(old, 12, [(40, 4, 10)])  # the weight it has: no step
    assert not old.changed
    soundedits.apply_weights(old, 12, [(40, 4, 5)])
    assert old.db.lists[40].events[4][1] == (12, 5) and old.undo() and not old.changed


def test_a_new_sound_path_is_free_beside_the_picked_file():
    assert soundedits.new_sound_path("data/sound/a.wav", ".wav", set()) == "data/sound/new_sound.wav"
    taken = {"data/sound/new_sound.wav", "data/sound/new_sound2.wav"}
    assert soundedits.new_sound_path("data/sound/a.wav", ".wav", taken) == "data/sound/new_sound3.wav"
    assert soundedits.new_sound_path("a.wav", ".mp3", set()) == "new_sound.mp3"


def test_a_replacing_clip_is_converted_off_the_document_and_then_put_there(old):
    clip = wav(0.25)
    job = soundedits.replace_clip_job(old, 1, clip, ".wav")
    assert job.name == "data/sound/a.wav" and not old.changed  # nothing is edited before the work is done
    job.apply(job.work())
    assert old.files()["data/sound/a.wav"] == clip
    with pytest.raises(olddoc.COldEditError, match="no sound 99"):
        soundedits.replace_clip_job(old, 99, clip, ".wav")
    bad = soundedits.replace_clip_job(old, 1, b"not audio", ".wav")
    with pytest.raises(olddoc.COldEditError):
        bad.work()


def test_a_spoken_line_job_makes_the_mp3_and_its_envelope_and_refuses_a_path_that_is_no_line(old, monkeypatch):
    refused = soundedits.replace_speech_job(old, "data/sound/a.wav", wav(0.1), ".wav")
    with pytest.raises(olddoc.COldEditError, match="not a speech line"):
        refused.work()
    job = soundedits.replace_speech_job(old, "data/loca/eng/speech/x/1.mp3", b"mp3", ".mp3")
    monkeypatch.setattr(olddoc, "convert_speech", lambda path, clip, suffix: {path: clip, path[:-4] + ".sp": b"sp"})
    files = soundedits.replace_speech_job(old, "data/loca/eng/speech/x/1.mp3", b"mp3", ".mp3").work()
    job.apply(files)
    assert set(old.files()) == {"data/loca/eng/speech/x/1.mp3", "data/loca/eng/speech/x/1.sp"}


def test_an_added_sound_takes_the_next_free_name_and_a_wav_or_mp3_needs_no_tool(old):
    clip = wav(0.1)
    first = soundedits.add_sound_job(old, 1, "", clip, ".wav")
    assert first.name == "data/sound/new_sound.wav" and first.work() == clip
    first.apply(clip)
    assert old.files()["data/sound/new_sound.wav"] == clip
    second = soundedits.add_sound_job(old, None, "data/sound/music/x.mp3", b"ID3y", ".mp3")
    assert second.name == "data/sound/music/new_sound.mp3" and second.work() == b"ID3y"
    again = soundedits.add_sound_job(old, 1, "", clip, ".wav")
    assert again.name == "data/sound/new_sound2.wav"  # the first one is taken now


def test_a_job_that_failed_is_said_and_a_result_is_not_an_error():
    assert soundedits.job_error(olddoc.COldEditError("no")) == tr("sound.cannot_error", error="no")
    assert soundedits.job_error(RuntimeError("boom")) == "boom"
    assert soundedits.job_error(b"bytes") is None and soundedits.job_error({"a": b""}) is None
