"""The info tip card, the list of sounds heard, the design view's tip of the selected element and the sounds Play mode
hands to the player (Qt, offscreen). docs/ui-editor.md "Info tips and sounds in Play mode"."""

from __future__ import annotations

import os
from types import SimpleNamespace

import pytest
from tests.uiedit.uieditfakes import open_scene, settle_window

from annotoolbox.uiengine import infotips
from annotoolbox.uiengine.components import sound

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

CARD = infotips.SCard((infotips.SRow("headline", "Granary"), infotips.SRow("line"), infotips.SRow("paragraph", "Stores grain."),
                       infotips.SRow("value", "Capacity", "30")), held_back=2)  # fmt: skip


def opened(window) -> None:
    """The composed scene open and laid out."""
    open_scene(window, "composed")
    settle_window(window)


def painter_on(width: int = 800, height: int = 600):
    from PySide6.QtGui import QColor, QImage, QPainter

    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(QColor(0, 0, 0))
    return image, QPainter(image)


def test_the_card_is_as_wide_as_its_wrap_and_taller_with_every_row(qt):
    from PySide6.QtGui import QFont

    from annotoolbox.uiedit import tipcard

    base = QFont()
    plain = infotips.SCard((infotips.SRow("paragraph", "Short"),))
    width, short = tipcard.size_of(base, plain)
    assert width == tipcard.WRAP_PX + 2 * tipcard.PAD_PX
    assert tipcard.size_of(base, CARD)[1] > short  # more rows, and the line that says two values need the game
    assert tipcard.size_of(base, infotips.SCard(plain.rows, held_back=1))[1] > short


def test_the_card_is_at_least_the_balancing_assets_width_and_says_how_many_conditions_it_did_not_check(qt):
    from PySide6.QtGui import QFont

    from annotoolbox.uiedit import tipcard

    base, rows = QFont(), (infotips.SRow("paragraph", "Short"),)
    narrow, wide = (
        tipcard.size_of(base, infotips.SCard(rows, min_width=100.0)),
        tipcard.size_of(base, infotips.SCard(rows, min_width=900.0)),
    )
    assert narrow[0] == tipcard.WRAP_PX + 2 * tipcard.PAD_PX and wide[0] == 900.0
    assert tipcard.size_of(base, infotips.SCard(rows, unchecked=2))[1] > narrow[1]


def test_a_card_is_drawn_inside_its_box(qt):
    from annotoolbox.uiedit import tipcard

    image, painter = painter_on()
    tipcard.draw_card(painter, CARD, (50.0, 60.0))
    painter.end()
    assert image.pixelColor(51, 61).red() != 0 or image.pixelColor(51, 61).blue() != 0  # the card's fill
    assert image.pixelColor(10, 10).red() == 0 and image.pixelColor(700, 500).red() == 0  # nothing outside it


def test_a_tip_hangs_on_its_area_by_its_alignment_and_one_with_no_area_follows_the_pointer(qt):
    from PySide6.QtCore import QPointF

    from annotoolbox.uiedit import tipcard

    preview = SimpleNamespace(m_zoom=0.5, m_offset=QPointF(10, 20), width=lambda: 800, height=lambda: 600)
    request = SimpleNamespace(
        area=(200.0, 200.0, 400.0, 300.0), area_alignment="Right", tip_alignment="Left", is_at_pointer=False
    )
    view = tipcard.CTipView()
    view.set(infotips.SShown(CARD, request), QPointF(5, 5))
    image, painter = painter_on()
    view.paint(painter, preview)
    painter.end()
    # the area on screen: x 110 to 210, y 120 to 170: the tip's left edge stands on x 210
    assert (
        image.pixelColor(211, 150).red() + image.pixelColor(211, 150).blue() > 0
        and image.pixelColor(150, 150).red() == 0
    )
    view.set(infotips.SShown(CARD, None), QPointF(300, 300))
    image, painter = painter_on()
    view.paint(painter, preview)
    painter.end()
    assert image.pixelColor(320, 320).blue() > 0
    assert view.text().startswith("Granary") and view.clear() and view.text() == "" and not view.clear()


def test_the_sounds_heard_are_listed_in_the_corner(qt):
    from annotoolbox.uiedit import tipcard

    image, painter = painter_on()
    tipcard.paint_heard(painter, [sound.SSoundEvent("Button", 900, "UI_Click", 5)], (800.0, 600.0))
    painter.end()
    assert image.pixelColor(12, 580).blue() > 0 and image.pixelColor(700, 20).red() == 0
    image, painter = painter_on()
    tipcard.paint_heard(painter, [], (800.0, 600.0))
    painter.end()
    assert image.pixelColor(12, 580).blue() == 0


def test_the_design_views_switch_shows_the_tip_of_the_selected_element_and_off_takes_it_down(window, monkeypatch):
    opened(window)
    from annotoolbox.uiedit import tipcard
    from annotoolbox.uiengine.components import tipshow

    shown = infotips.SShown(CARD, None)
    asked: list = []
    monkeypatch.setattr(tipshow, "shown_tip", lambda ctx, frame, session, under: asked.append(under) or shown)
    selected = next(hit.element for hit in window.m_frame.hits if hit.element.kind != "template")
    window._pick(selected)
    assert window.design_tip.m_shown is None  # the switch is off by default
    window.tip_action.trigger()
    assert window.design_tip.m_shown is shown and asked and all(hit.element.node is selected.node for hit in asked[-1])
    window._pick(None)
    assert window.design_tip.m_shown is None
    window._pick(selected)
    assert window.design_tip.m_shown is shown
    window.tip_action.trigger()
    assert window.design_tip.m_shown is None
    tipcard.refresh(SimpleNamespace(m_selected=None, m_frame=None))  # a window still being built has no tip view


def test_sounds_fired_since_the_last_frame_go_to_the_player_once(window, monkeypatch):
    opened(window)
    play, played = window.play, []
    monkeypatch.setattr(play.m_sounds, "play", lambda ctx, event: played.append(event.guid))
    session = play.m_session
    session.heard = [
        sound.SSoundEvent("A", 1, "", 0),
        sound.SSoundEvent("B", 2, "", 0),
        sound.SSoundEvent("C", 3, "", 0),
    ]
    session.heard_count = 3
    play._play_heard(window.m_ctx)
    assert played == [1, 2, 3]
    play._play_heard(window.m_ctx)
    assert played == [1, 2, 3]  # nothing new
    session.heard, session.heard_count = [*session.heard, sound.SSoundEvent("D", 4, "", 0)][-3:], 4
    play._play_heard(window.m_ctx)
    assert played == [1, 2, 3, 4]
    session.clear()
    session.heard, session.heard_count = [sound.SSoundEvent("E", 5, "", 0)], 1  # a session cleared starts over
    play._play_heard(window.m_ctx)
    assert played[-1] == 5


def test_a_sound_is_played_only_when_the_switch_is_on_and_a_failure_is_said_in_the_status_bar(window, monkeypatch):
    opened(window)
    player, ctx = window.play.m_sounds, window.m_ctx
    window.m_is_layout_synchronous = True
    event = sound.SSoundEvent("Button", 900, "UI_Click", 5)
    monkeypatch.setattr(sound, "clip_of", lambda tree, wwise_id: pytest.fail("the switch is off"))
    player.m_is_on = False
    player.play(ctx, event)
    player.m_is_on = True
    player.play(ctx, sound.SSoundEvent("Button", 901, "", 0))
    assert "no Wwise event" in window.statusBar().currentMessage()
    monkeypatch.setattr(sound, "clip_of", lambda tree, wwise_id: None)
    player.play(ctx, event)
    assert "UI_Click" in window.statusBar().currentMessage() and "no bank" in window.statusBar().currentMessage()
    monkeypatch.setattr(sound, "clip_of", lambda tree, wwise_id: ("1.wem", b"not audio"))
    player.play(ctx, event)
    assert "RIFF" in window.statusBar().currentMessage()  # the player says why the clip cannot be decoded


def test_the_preview_draws_the_backdrop_items_before_the_scenes_own_and_keeps_the_scenes_boxes(window, monkeypatch):
    opened(window)
    preview, frame = window.preview, window.m_frame
    assert preview._with_backdrop(frame) is frame  # none asked for
    marker = frame.items[0].__class__("box", frame.items[0].matrix, (1.0, 1.0))
    monkeypatch.setattr(preview.m_backdrop, "items", lambda ctx, placed: [marker])
    preview.show_frame(frame, window.m_pictures, window.m_ctx)
    drawn = preview._with_backdrop(frame)
    assert (
        drawn.items[0] is marker
        and drawn.items[1:] == frame.items
        and drawn.boxes is frame.boxes
        and drawn.hits is frame.hits
    )
    assert len(frame.items) == len(drawn.items) - 1  # the scene's own frame is not changed
    monkeypatch.undo()
    preview.show_frame(frame, window.m_pictures)  # no layout context: no backdrop
    assert preview.m_under == []


def test_the_layout_job_makes_the_backdrop_and_the_preview_only_shows_it(window, monkeypatch):
    opened(window)
    window.m_is_layout_synchronous = True
    marker = window.m_frame.items[0].__class__("box", window.m_frame.items[0].matrix, (1.0, 1.0))
    monkeypatch.setattr(window.preview.m_backdrop, "items", lambda ctx, frame: [marker])
    handed, show = [], window.preview.show_frame
    monkeypatch.setattr(
        window.preview,
        "show_frame",
        lambda frame, pictures, ctx=None, under=None: handed.append(under) or show(frame, pictures, ctx, under),
    )
    window._redraw()
    assert handed[-1] == [marker] and window.preview.m_under == [marker]


def test_the_window_gives_the_preview_the_backdrop_its_scene_asks_for(window, monkeypatch):
    opened(window)
    marker = window.m_frame.items[0].__class__("box", window.m_frame.items[0].matrix, (1.0, 1.0))
    monkeypatch.setattr(window.preview.m_backdrop, "items", lambda ctx, frame: [marker])
    window._show_frame()
    assert window.preview.m_under == [marker]
