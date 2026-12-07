"""``Hyperlink``, ``ContextMenuMarker``, ``InfoTipArea``, ``WidgetMarker``, ``Zoom`` under the pointer: what a fired
event, a right press, the wheel and a resting pointer give through the dispatcher."""

from __future__ import annotations

import pytest
from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine.components import hyperlink, infotiparea, interactions, widgetmarker, zoom

LINK, MARKER, AREA, WIDGET, MAP = 2, 3, 4, 5, 6


def test_a_fired_open_url_says_that_the_game_opens_nothing(carries):
    carries("Link", {hyperlink.LINK: LINK})
    link = hit("Link", {(LINK, hyperlink.URL): "https://example.org/help", (LINK, hyperlink.OPEN_URL): True})
    session = interactions.SSession()
    out = interactions.fired(None, frame_of(link), session, 0.0)
    assert "https://example.org/help" in out.note and not out.kept
    assert interactions.fired(None, frame_of(link), session, 0.1).note == ""  # an event fires once


def test_a_link_without_an_address_names_none():
    assert hyperlink.note(hit("Link"), LINK) == "Hyperlink -: Anno 117 opens nothing"


def test_a_right_press_shows_the_menu_of_the_topmost_enabled_marker_and_a_left_press_takes_it_down(carries):
    carries("Menu", {hyperlink.MARKER: MARKER})
    enabled, off = hit("Menu", {(MARKER, hyperlink.ENABLED): True}), hit("Menu", {(MARKER, hyperlink.ENABLED): False})
    assert hyperlink.context_target([(enabled, MARKER)], [enabled]) == (enabled, MARKER)
    assert hyperlink.context_target([(off, MARKER)], [off]) is None
    assert hyperlink.context_target([(enabled, MARKER)], [hit("World")]) is None
    session = interactions.SSession()
    shown = interactions.context_press(None, frame_of(enabled), session, [enabled])
    assert shown.kept == [(enabled.trail, (MARKER, hyperlink.SHOWS), True)] and "Menu" in shown.note
    assert interactions.context_press(None, frame_of(enabled), session, []) is None
    open_menu = hit("Menu", {(MARKER, hyperlink.SHOWS): True})
    closed = interactions.close_menus(None, frame_of(open_menu), session)
    assert closed.kept == [(open_menu.trail, (MARKER, hyperlink.SHOWS), False)]
    assert interactions.close_menus(None, frame_of(enabled), session) is None


def test_an_info_tip_area_names_the_tips_whose_flags_are_on():
    area = hit(
        "Area", {(AREA, infotiparea.IDS[0]): True, (AREA, infotiparea.IDS[2]): True, (AREA, infotiparea.IDS[1]): False}
    )
    assert infotiparea.tip_ids(area, AREA) == [1, 3]
    off = hit("Area", {(AREA, infotiparea.ENABLED): False, (AREA, infotiparea.IDS[0]): True})
    assert infotiparea.tip_ids(off, AREA) == []


def test_the_pointer_collects_the_marker_line_as_the_world_objects_stand_in_and_the_area_adds_none(carries):
    carries("Area", {infotiparea.GUID: AREA})
    carries("Marker", {widgetmarker.GUID: WIDGET})
    area = hit("Area", {(AREA, infotiparea.IDS[1]): True})
    marker = hit("Marker", {(WIDGET, widgetmarker.CONTEXT): "the island"})
    found = interactions.lines(None, [marker, area])
    assert len(found) == 1 and "island" in found[0] and "no world object" in found[0]


def test_a_marker_without_an_object_has_no_line():
    assert widgetmarker.context(hit("Marker"), WIDGET) is None
    assert widgetmarker.line("") == ""


def test_the_wheel_over_a_map_zooms_it_and_the_pointer_gives_it_its_place(carries):
    carries("Map", {zoom.GUID: MAP})
    values = {(MAP, zoom.MIN_SCALE): 1.0, (MAP, zoom.MAX_SCALE): 3.0, (MAP, zoom.STEP): 0.5, (MAP, zoom.SCALE): (1.0, 1.0, 1.0),
              (MAP, zoom.POSITION): (0.0, 0.0, 0.0)}  # fmt: skip
    world, session = hit("Map", values, size=(200.0, 100.0)), interactions.SSession()
    out = interactions.wheel(None, session, [world], (100.0, 50.0), 1, 0.0)
    assert out.kept == [(world.trail, (MAP, zoom.SCALE_TARGET), 1.5)]  # the scale itself glides there (``tick``)
    assert interactions.wheel(None, session, [hit("Other")], (0.0, 0.0), 1, 0.0) is None
    flags = interactions.hovering(None, [world], (100.0, 50.0))[world.trail]
    assert flags[(MAP, zoom.IS_FOCUSED)] is True
    assert flags[(MAP, zoom.CURSOR)] == pytest.approx((100.0, 50.0, 0.0))


def test_the_clock_glides_a_zoom_to_its_target_and_then_lets_it_go(carries):
    carries("Map", {zoom.GUID: MAP})
    values = {(MAP, zoom.MIN_SCALE): 1.0, (MAP, zoom.MAX_SCALE): 3.0, (MAP, zoom.STEP): 0.5, (MAP, zoom.SCALE): (1.0, 1.0, 1.0),
              (MAP, zoom.POSITION): (0.0, 0.0, 0.0)}  # fmt: skip
    world, session = hit("Map", values, size=(200.0, 100.0)), interactions.SSession()
    interactions.wheel(None, session, [world], (100.0, 50.0), 1, 0.0)
    assert interactions.is_timed(None, frame_of(world), session)
    first = {path: held for _, path, held in interactions.tick(None, frame_of(world), session, 0.1)}
    assert first[(MAP, zoom.SCALE)] == pytest.approx((1.2, 1.2, 1.0))  # 2 a second for 0.1 s
    assert first[(MAP, zoom.POSITION)] == pytest.approx((-20.0, -10.0, 0.0))
    last = {path: held for _, path, held in interactions.tick(None, frame_of(world), session, 0.6)}
    assert last[(MAP, zoom.SCALE)] == (1.5, 1.5, 1.0) and not session.glides  # arrived: the glide ends
