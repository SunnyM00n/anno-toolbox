"""The older games' sound tables without a window: the rows of a database, a timeline's placements and the database
a timeline's ids are read in."""

from __future__ import annotations

from tests.sound.soundfakes import DB, tree_of

from annotoolbox.formats import sndtimeline, sounddb
from annotoolbox.gamedata import sounds

TIMELINE = sndtimeline.STimeline(
    "mill.snd", {6001: 1000}, {6001: [sndtimeline.SPlacement(1, 0), sndtimeline.SPlacement(12, -1)]}
)


def test_a_database_gives_its_sound_list_and_ambient_rows():
    database = sounddb.read(DB)
    sound_rows = sounds.sound_rows(database)
    assert len(sound_rows) == 2 and sound_rows[0][1] == 1 and sound_rows[0][0][:2] == ["1", "data/sound/a.wav"]
    list_rows = sounds.list_rows(database)
    assert len(list_rows) == 3 and all(sound is not None for _cells, sound in list_rows)
    assert list_rows[0][0][4] == sounds.file_of(database, list_rows[0][1])
    ambient = sounds.ambient_rows(database)
    assert ambient[0][0][1] == "amb" and ambient[0][1] is None


def test_a_sound_the_database_lacks_says_so():
    assert sounds.file_of(sounddb.SSoundDb(), 7) != ""


def test_a_timeline_row_names_the_file_of_its_sound_and_whole_sequence_placements():
    database = sounddb.read(DB)
    rows = sounds.timeline_rows(TIMELINE, database)
    assert [sound for _cells, sound in rows] == [1, 12]
    assert rows[0][0][:4] == ["6001", "1000", "0", "1"] and rows[0][0][4] == "data/sound/a.wav"
    assert rows[1][0][2] == sounds.tr("viewer.whole_sequence")  # at_ms below zero: the whole sequence


def test_a_sequence_without_a_placement_has_one_empty_row():
    rows = sounds.timeline_rows(sndtimeline.STimeline("x.snd", {5: 300}, {}), sounddb.SSoundDb())
    assert rows == [(["5", "300", "", "", ""], None)]


def test_the_database_of_a_game_is_the_last_one_that_reads_and_an_empty_one_when_none_does():
    tree = tree_of({"data/sound/sounddatabase.xml": DB, "data/addon/sounddatabase.xml": b"<nothing/>"})
    assert len(sounds.database_of(tree).sounds) == 2  # the add-on's does not read: the base game's is taken
    assert sounds.database_of(tree_of({"data/a.wav": b""})).sounds == {}


def test_a_speech_envelope_plays_the_mp3_beside_it():
    assert sounds.speech_clip("data/loca/eng/speech/x/1.sp") == "data/loca/eng/speech/x/1.mp3"
