"""``Drag`` and ``DropZone``: a press on a source starts the drag, a zone takes what its allowed type names, the first
valid zone under the pointer is the current one, and a release over it drops."""

from __future__ import annotations

from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine.components import dragdrop, interactions

DRAG, ZONE = 2, 3
ITEM, OTHER = 0x5436AD22, 0x5772A8F6  # halo.DragType ItemSocket, CargoProductStack


def _source(drag_type=ITEM, enabled=True):
    return hit("Item", {(DRAG, dragdrop.D_TYPE): drag_type, (DRAG, dragdrop.D_ENABLED): enabled})


def _zone(name, allowed, at, enabled=True):
    return hit(name, {(ZONE, dragdrop.Z_ALLOWED): allowed, (ZONE, dragdrop.Z_ENABLED): enabled}, at=at)


def test_a_source_needs_to_be_enabled_and_to_have_a_type():
    assert dragdrop.source(_source(), DRAG)
    assert not dragdrop.source(_source(enabled=False), DRAG)
    assert not dragdrop.source(_source(drag_type=dragdrop.INVALID), DRAG)


def test_a_zone_is_valid_for_its_allowed_type_and_while_enabled():
    source = _source()
    assert dragdrop.is_valid(_zone("A", ITEM, (200.0, 0.0)), ZONE, source, DRAG)
    assert not dragdrop.is_valid(_zone("B", OTHER, (200.0, 0.0)), ZONE, source, DRAG)
    assert not dragdrop.is_valid(_zone("C", ITEM, (200.0, 0.0), enabled=False), ZONE, source, DRAG)


def test_the_first_valid_zone_under_the_pointer_is_the_current_one():
    source = _source()
    wrong, first, second = (
        _zone("Wrong", OTHER, (0.0, 0.0)),
        _zone("First", ITEM, (0.0, 0.0)),
        _zone("Second", ITEM, (0.0, 0.0)),
    )
    zones = [(wrong, ZONE), (first, ZONE), (second, ZONE)]
    assert dragdrop.current(zones, source, DRAG, [wrong, first, second]) == (first, ZONE)
    assert dragdrop.current(zones, source, DRAG, [wrong]) is None
    found = dragdrop.values(zones, source, DRAG, [wrong, first, second])
    assert found[source.trail] == {(DRAG, dragdrop.D_ACTIVE): True}
    assert [found[zone.trail][(ZONE, dragdrop.Z_CURRENT)] for zone in (wrong, first, second)] == [False, True, False]
    assert [found[zone.trail][(ZONE, dragdrop.Z_VALID)] for zone in (wrong, first, second)] == [False, True, True]


def test_play_mode_carries_a_press_on_a_source_to_a_zone(carries):
    source, zone = _source(), _zone("Zone", ITEM, (200.0, 0.0))
    carries("Item", {dragdrop.DRAG: DRAG})
    carries("Zone", {dragdrop.ZONE: ZONE})
    session, frame = interactions.SSession(), frame_of(source, zone)
    carry = interactions.begin_carry(None, [source], (10.0, 10.0))
    assert carry is not None and not carry.has_moved
    started = interactions.carry_values(None, frame, session, carry, [source], (10.0, 10.0))
    assert started[source.trail] == {(DRAG, dragdrop.D_ACTIVE): True} and not carry.has_moved  # a press is a drag
    found = interactions.carry_values(None, frame, session, carry, [zone], (210.0, 10.0))
    assert found[zone.trail][(ZONE, dragdrop.Z_CURRENT)] is True and carry.has_moved
    assert interactions.drop(None, frame, session, carry, [zone]) == {zone.trail: {(ZONE, dragdrop.Z_DROPPED): True}}
    assert interactions.drop(None, frame, session, carry, [source]) == {}


def test_a_disabled_source_is_not_carried(carries):
    carries("Item", {dragdrop.DRAG: DRAG})
    assert interactions.begin_carry(None, [_source(enabled=False)], (0.0, 0.0)) is None
