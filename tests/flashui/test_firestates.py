"""``flashui/firestates`` through ``CFlashDocument``: frame labels as states, animated depths as tracks, and the code's
data fields and events as slots, on small synthetic movies."""

from __future__ import annotations

import struct

from tests.flashui.abcfakes import abc_file
from tests.flashui.flashuifakes import animated_movie, place_bytes, rect_shape, show_tag, timeline_movie

from annotoolbox.flashui.docfacade import CFlashDocument
from annotoolbox.flashui.uidoc import CMovieDoc
from annotoolbox.flashui.uiproject import CProject
from annotoolbox.formats import feuread, feuwrite
from annotoolbox.formats.feuread import STag
from annotoolbox.uimodel import curves
from annotoolbox.uimodel.records import EStateKind
from annotoolbox.uimodel.values import EValueKind


def _document(movie: feuread.SMovie) -> CFlashDocument:
    return CFlashDocument(CMovieDoc("test.feu", feuwrite.write(movie), CProject()))


def test_the_frame_labels_of_the_stage_are_named_states_with_their_frames():
    document = CFlashDocument(CMovieDoc("test.feu", feuwrite.write(animated_movie()), CProject()))
    states = document.states(document.tree().children[0])
    assert [(state.kind, state.name) for state in states] == [(EStateKind.NAMED, "up"), (EStateKind.NAMED, "down")]
    assert [(prop.key, prop.value) for prop in states[0].properties] == [("first_frame", 1), ("last_frame", 1)]
    assert [(prop.key, prop.value) for prop in states[1].properties] == [("first_frame", 2), ("last_frame", 3)]
    assert document.states(document.tree()) == ()  # the movie row itself has no frames


def test_a_depth_whose_position_or_alpha_changes_is_a_held_track():
    document = CFlashDocument(CMovieDoc("test.feu", feuwrite.write(animated_movie()), CProject()))
    stage = document.tree().children[0]
    tracks = {track.property_key: track for track in document.tracks(stage)}
    assert set(tracks) == {"depth 1 position", "depth 1 alpha"}
    position = tracks["depth 1 position"]
    assert [(key.time_s, key.value, key.ease) for key in position.keys] == [
        (0.0, (0.0, 0.0), curves.HOLD),
        (1 / 30, (10.0, 0.0), curves.HOLD),
    ]
    assert [key.value for key in tracks["depth 1 alpha"].keys] == [1.0, 0.5]
    assert all(track.node_id == stage.id for track in tracks.values())


def test_a_depth_that_never_changes_has_no_track():
    movie = timeline_movie(
        STag(feuread.DEFINE_SHAPE, rect_shape(1, (255, 0, 0))),
        STag(feuread.PLACE_OBJECT2, place_bytes(1, 1)),
        show_tag(),
        show_tag(),
    )
    document = _document(movie)
    assert document.tracks(document.tree().children[0]) == ()


def test_the_code_gives_data_fields_and_events_as_slots():
    movie = timeline_movie(STag(feuread.DO_ABC, struct.pack("<I", 1) + b"\0" + abc_file()), show_tag())
    found = {slot.path: slot for slot in _document(movie).slots()}
    assert found["ScreenFrameBase.Title"].kind is EValueKind.TEXT
    assert (
        found["Screen.this.Name.OnGo"].kind is EValueKind.EVENT
        and found["Screen.this.Name.OnGo"].sample == "call to the game"
    )
    assert found["Screen.this.btn:click"].sample == "this.OnClick"


def test_code_that_does_not_read_gives_no_slots():
    movie = timeline_movie(STag(feuread.DO_ABC, struct.pack("<I", 1) + b"\0" + b"not byte code"), show_tag())
    assert _document(movie).slots() == ()
