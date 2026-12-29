"""2070's camera sequence files (formats/sequence2070): the tracks, the binary position and the failure paths."""

from __future__ import annotations

import pytest
from tests.formats import sequencefakes as fake

from annotoolbox.formats import sequence2070


def _two_sequences() -> bytes:
    return fake.file(
        fake.sequence(
            "intro_seq_01",
            [fake.camera_key(5146, 535.5, 17.0, 422.25), fake.camera_key(0, 566.5, 7.0, 455.5, ease_in=1)],
            variables=[(900, "intro_text_01", 1), (300, "var_MsgShow", 11)],
        ),
        fake.sequence("Ark", [], actors=True),
    )


def test_a_file_holds_its_sequences_by_name():
    sequences = sequence2070.read(_two_sequences())
    assert list(sequences) == ["intro_seq_01", "Ark"]


def test_a_camera_key_has_its_time_place_field_of_view_and_ease_and_the_keys_are_sorted_by_time():
    camera = sequence2070.read(_two_sequences())["intro_seq_01"].camera
    assert [key.time_ms for key in camera] == [0, 5146]
    first = camera[0]
    assert (first.x, first.y, first.z) == (566.5, 7.0, 455.5)
    assert first.is_eased_in and not first.is_eased_out and first.fov == pytest.approx(0.4)


def test_the_variable_track_is_sorted_and_its_length_is_the_last_key_of_any_track():
    sequence = sequence2070.read(_two_sequences())["intro_seq_01"]
    assert [(key.time_ms, key.name, key.value) for key in sequence.variables] == [
        (300, "var_MsgShow", 11),
        (900, "intro_text_01", 1),
    ]
    assert sequence.length_ms == 5146


def test_an_actor_key_names_its_model_and_animation():
    (actor,) = sequence2070.read(_two_sequences())["Ark"].actors
    assert actor.model.endswith("ship.cfg") and actor.animation == 1000 and (actor.x, actor.z) == (1.0, 2.0)
    assert sequence2070.read(_two_sequences())["Ark"].length_ms == 100


def test_a_position_with_bytes_that_look_like_markup_is_still_read():
    nasty = fake.position(60.0, 0.0, 62.0, header=b"<]>>")  # 0x3c, 0x5d, 0x3e in the header
    key = fake.camera_key(10, 1.0, 2.0, 3.0).replace(fake.position(1.0, 2.0, 3.0), nasty)
    (camera,) = sequence2070.read(fake.file(fake.sequence("a", [key])))["a"].camera
    assert (camera.x, camera.z) == (60.0, 62.0)


def test_the_first_entry_of_a_name_that_occurs_twice_is_kept():
    data = fake.file(
        fake.sequence("a", [fake.camera_key(1, 1, 1, 1)]), fake.sequence("a", [fake.camera_key(2, 2, 2, 2)])
    )
    assert sequence2070.read(data)["a"].camera[0].time_ms == 1


@pytest.mark.parametrize("data", [b"", b"<other/>", b"<CameraControl></CameraControl>", b"<CameraControl><Sequences>"])
def test_a_file_that_is_not_a_sequence_file_is_reported(data):
    with pytest.raises(sequence2070.CSequenceError):
        sequence2070.read(data)
