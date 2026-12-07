"""``ListAnimation`` and ``SpriteAnimation``: their rules, and the clock Play mode runs them by."""

from __future__ import annotations

import pytest
from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine.components import interactions, listanimation, spriteanimation

LIST, SPRITE = 2, 3


def _item(name="Item", values: dict | None = None, parent: tuple = ()):
    base = {(LIST, listanimation.INTERVAL): 200, (LIST, listanimation.START_INDEX): 0, (LIST, listanimation.GROUP): 1,
            (LIST, listanimation.DIRECTION): listanimation.FORWARD}  # fmt: skip
    return hit(name, {**base, **{(LIST, key): value for key, value in (values or {}).items()}}, parent=parent)


def _sheet(values: dict | None = None):
    base = {
        (SPRITE, spriteanimation.ROWS): 2,
        (SPRITE, spriteanimation.COLUMNS): 4,
        (SPRITE, spriteanimation.RATE): 10,
        (SPRITE, spriteanimation.START_AT): 0,
        (SPRITE, spriteanimation.END_AT): 7,
        (SPRITE, spriteanimation.LOOPS): 1,
    }
    return hit(
        "Sheet", {**base, **{(SPRITE, key): value for key, value in (values or {}).items()}}, size=(400.0, 200.0)
    )


def test_each_item_waits_for_the_items_before_it_in_the_start_order():
    item = _item()
    assert [listanimation.delay(item, LIST, i, 4) for i in range(4)] == [
        (0.0, False),
        (0.2, False),
        (0.4, False),
        (0.6, True),
    ]


def test_a_list_started_in_the_middle_wraps_round_and_a_backward_one_counts_down():
    middle = {listanimation.START_INDEX: 2}
    assert [listanimation.steps(i, 4, 2, listanimation.FORWARD)[0] for i in range(4)] == [2, 3, 0, 1]
    assert listanimation.delay(_item(values=middle), LIST, 1, 4)[0] == pytest.approx(0.6)
    assert [listanimation.steps(i, 4, 2, listanimation.BACKWARD)[0] for i in range(4)] == [2, 1, 0, 3]


def test_a_group_starts_together_and_both_ways_start_from_the_start_index_outwards():
    grouped = _item(values={listanimation.GROUP: 2})
    assert [listanimation.delay(grouped, LIST, i, 5)[0] for i in range(5)] == pytest.approx([0.0, 0.0, 0.2, 0.2, 0.4])
    assert [listanimation.steps(i, 4, 0, listanimation.BOTH) for i in range(4)] == [
        (0, False),
        (1, False),
        (2, True),
        (1, False),
    ]
    assert [listanimation.steps(i, 5, 0, listanimation.BOTH)[1] for i in range(5)] == [False, False, False, True, False]


def test_an_unknown_direction_starts_every_item_at_once():
    assert listanimation.steps(3, 4, 0, None) == (0, False)
    assert listanimation.steps(0, 0, 0, listanimation.FORWARD) == (0, False)


def test_the_sprites_run_along_the_range_and_stay_on_the_last_after_the_loops():
    sheet = _sheet({spriteanimation.END_AT: 2})
    assert [spriteanimation.at(sheet, SPRITE, t)[0] for t in (0.0, 0.1, 0.2)] == [0, 1, 2]
    assert spriteanimation.at(sheet, SPRITE, 0.3) == (2, True)  # one loop of three sprites is done


def test_an_endless_animation_wraps_and_zero_loops_play_once():
    endless = _sheet({spriteanimation.END_AT: 2, spriteanimation.LOOPS: -1})
    assert spriteanimation.at(endless, SPRITE, 0.3) == (0, False)
    below = _sheet({spriteanimation.END_AT: 2, spriteanimation.LOOPS: -2})  # counts down from below, never 0 or 1
    assert spriteanimation.at(below, SPRITE, 5.0)[1] is False
    once = _sheet({spriteanimation.END_AT: 2, spriteanimation.LOOPS: 0})
    assert spriteanimation.at(once, SPRITE, 0.1) == (1, False)
    assert spriteanimation.at(once, SPRITE, 5.0) == (2, True)
    twice = _sheet({spriteanimation.END_AT: 1, spriteanimation.LOOPS: 2})
    assert spriteanimation.at(twice, SPRITE, 0.3) == (1, False)  # the second loop
    assert spriteanimation.at(twice, SPRITE, 0.4) == (1, True)


def test_playing_backward_starts_at_the_end_sprite_and_rests_there():
    sheet = _sheet({spriteanimation.BACKWARD: True, spriteanimation.END_AT: 3})
    assert spriteanimation.sprites(sheet, SPRITE) == [3, 2, 1, 0]
    assert spriteanimation.rest(sheet, SPRITE) == 3
    assert spriteanimation.rest(_sheet(), SPRITE) == 0


def test_a_sheet_without_cells_or_a_range_does_not_start():
    assert spriteanimation.sprites(_sheet({spriteanimation.COLUMNS: 0}), SPRITE) == []
    assert spriteanimation.sprites(_sheet({spriteanimation.END_AT: 0}), SPRITE) == []
    assert spriteanimation.sprites(_sheet({spriteanimation.START_AT: 5, spriteanimation.END_AT: 2}), SPRITE) == []


def test_a_sprite_is_a_cell_whose_centre_is_taken_from_the_sheets():
    scale, offset = spriteanimation.cut(_sheet(), SPRITE, 5)  # column 1, row 1 of 4 x 2 on a sheet of 400 x 200
    assert scale == (0.25, 0.5)
    assert offset == pytest.approx((-50.0, 50.0))
    assert spriteanimation.cut(_sheet(), SPRITE, 0)[1] == pytest.approx((-150.0, -50.0))


def test_the_clock_advances_an_auto_start_sprite_and_gives_only_what_changed(carries):
    sheet = _sheet({spriteanimation.AUTO_START: True, spriteanimation.END_AT: 2})
    carries("Sheet", {spriteanimation.GUID: SPRITE})
    session, frame = interactions.SSession(), frame_of(sheet)
    first = interactions.tick(None, frame, session, 1.0)
    assert (sheet.trail, (SPRITE, spriteanimation.CURRENT), 0) in first
    assert (sheet.trail, (spriteanimation.UV_SCALE,), (0.25, 0.5)) in first
    assert interactions.tick(None, frame, session, 1.05) == []  # still the first sprite
    later = interactions.tick(None, frame, session, 1.15)
    assert [(path, value) for _, path, value in later if len(path) == 2] == [((SPRITE, spriteanimation.CURRENT), 1)]


def test_a_sheet_that_has_not_started_stands_at_its_first_sprite(carries):
    carries("Sheet", {spriteanimation.GUID: SPRITE})
    session, frame = interactions.SSession(), frame_of(_sheet())
    found = interactions.tick(None, frame, session, 3.0)
    assert [value for _, path, value in found if path == (SPRITE, spriteanimation.CURRENT)] == [0]
    assert not any(path == (SPRITE, spriteanimation.COMPLETED) for _, path, _ in found)


def test_a_stop_holds_the_sprite_and_a_start_event_runs_it_from_then(carries):
    running = _sheet({spriteanimation.END_AT: 2})
    carries("Sheet", {spriteanimation.GUID: SPRITE})
    session = interactions.SSession()
    started = frame_of(_sheet({spriteanimation.END_AT: 2, spriteanimation.START: True}))
    interactions.fired(None, started, session, 5.0)
    assert interactions.tick(None, frame_of(running), session, 5.1)[0][2] == 1
    stopped = frame_of(_sheet({spriteanimation.END_AT: 2, spriteanimation.STOP: True}))
    interactions.fired(None, stopped, session, 5.15)
    assert interactions.tick(None, frame_of(running), session, 6.0) == []


def test_an_item_gives_its_finished_events_once_its_delay_has_passed(carries):
    items = hit("Items")
    last = _item("Item1", {listanimation.START: True}, parent=items.trail)
    first = _item("Item0", {listanimation.START: True}, parent=items.trail)
    carries("Item0", {listanimation.GUID: LIST})
    carries("Item1", {listanimation.GUID: LIST})
    session, frame = interactions.SSession(), frame_of(items, first, last)
    interactions.fired(None, frame, session, 1.0)
    early = interactions.tick(None, frame, session, 1.1)
    assert {(trail[-1][0], path[1]): value for trail, path, value in early} == {
        ("Item0", listanimation.FINISHED): True,
        ("Item0", listanimation.LAST): False,
        ("Item1", listanimation.FINISHED): False,
        ("Item1", listanimation.LAST): False,
    }
    done = interactions.tick(None, frame, session, 1.25)
    assert {(trail[-1][0], path[1]): value for trail, path, value in done} == {
        ("Item1", listanimation.FINISHED): True,
        ("Item1", listanimation.LAST): True,
    }
    assert interactions.is_timed(None, frame, session)


def test_a_stopped_countdown_gives_no_event(carries):
    item = _item("Item0", {listanimation.START: True})
    carries("Item0", {listanimation.GUID: LIST})
    session = interactions.SSession()
    interactions.fired(None, frame_of(item), session, 0.0)
    stopped = frame_of(_item("Item0", {listanimation.STOP: True}))
    interactions.fired(None, stopped, session, 0.05)
    assert interactions.tick(None, stopped, session, 5.0) == []
