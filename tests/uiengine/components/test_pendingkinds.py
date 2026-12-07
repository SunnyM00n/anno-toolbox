"""The components whose values need the running game keep their declared default and say why; the GUIDs 117 has no
behaviour for stay inert."""

from __future__ import annotations

from annotoolbox.uiengine.components import inert, lookup, mousehandlerposition, positioning

NEEDS_THE_GAME = (mousehandlerposition.MOUSE_HANDLER_POSITION_GUID,)


def test_each_kind_that_waits_for_the_game_computes_nothing_and_says_why():
    for guid in NEEDS_THE_GAME:
        assert lookup.KINDS[guid].outputs == {}
        assert lookup.PENDING[guid]  # what keeps the declared value, and why


def test_a_computed_kind_that_is_held_back_in_part_says_what_is_missing():
    assert set(lookup.PENDING) >= {
        *NEEDS_THE_GAME,
        positioning.POSITIONING_GUID,
        "b5dc670a",
        "bb44cc5c",
        "99245dee",
        "62513504",
    }


def test_the_guids_without_a_file_belong_to_no_kind():
    assert set(inert.INERT) == {"d248ee15", "47865112", "c58a801d", "dc0fc6a4", "68ab49eb"}
    assert not set(inert.INERT) & set(lookup.KINDS)
