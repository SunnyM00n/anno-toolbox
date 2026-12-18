"""``flashui/firepage`` and the Flash window's use of it: the frames to choose from, a later frame drawn by the shared
canvas, the layout findings, the comparison with a screenshot, and the checks dock."""

from __future__ import annotations

import numpy as np
import pytest
from tests.flashui.flashuifakes import (
    TEXT,
    animated_movie,
    one_frame_movie,
    place_bytes,
    rect_shape,
    show_tag,
    timeline_movie,
)
from tests.othergames.othergamesfakes import MOVIE, make_game, ui_files

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from annotoolbox.flashui import firepage
from annotoolbox.formats import feuread, feuwrite
from annotoolbox.formats.feuread import STag
from annotoolbox.uimodel import sources

PLACE3 = feuread.PLACE_OBJECT3


def _blended() -> feuread.SMovie:
    body = bytes([0x02, 0x02]) + (1).to_bytes(2, "little") + (1).to_bytes(2, "little") + bytes([5])  # blend mode 5
    return one_frame_movie(STag(feuread.DEFINE_SHAPE, rect_shape(1, (255, 0, 0))), STag(PLACE3, body))


@pytest.fixture(autouse=True)
def _application():
    QApplication.instance() or QApplication([])


def test_the_frames_are_listed_with_the_labels_each_starts():
    texts = [(text, number) for text, number in firepage.frame_choices(animated_movie())]
    assert [number for _text, number in texts] == [1, 2, 3]
    assert "up" in texts[0][0] and "down" in texts[1][0] and texts[2][0].endswith("3")


def test_a_movie_whose_timeline_does_not_read_has_no_frames_to_choose():
    broken = timeline_movie(
        STag(feuread.PLACE_OBJECT2, bytes([0x01]) + (5).to_bytes(2, "little") + b"\0\0"), show_tag()
    )
    assert firepage.frame_choices(broken) == []


def test_a_later_frame_is_drawn_where_the_object_moved_to():
    movie = animated_movie()
    first, second = firepage.draw(movie, 1, 1.0, None, None), firepage.draw(movie, 2, 1.0, None, None)
    assert (first.width(), first.height()) == (20, 10)
    assert first.pixelColor(1, 1).getRgb()[:3] == (255, 0, 0) and second.pixelColor(1, 1).getRgb()[:3] == (30, 30, 30)
    assert (
        second.pixelColor(11, 1).red() > 100 and first.pixelColor(11, 1).red() == 30
    )  # moved by ten pixels, half faded


def test_the_findings_name_what_the_canvas_cannot_draw_and_a_text_wider_than_its_box():
    notes = [finding.message for finding in firepage.findings(_blended(), 1, None, None)]
    assert notes == ["blend mode 5"]
    narrow = feuread.SEditText(
        5, (0, 200, 0, 400), TEXT.flags, 1, None, 240, (1, 2, 3, 255), None, None, "", "x" * 60, b""
    )
    movie = one_frame_movie(
        STag(feuread.DEFINE_EDIT_TEXT, feuwrite.encode_edit_text(narrow)),
        STag(feuread.PLACE_OBJECT2, place_bytes(5, 1)),
    )
    assert any(finding.check == "text" for finding in firepage.findings(movie, 1, None, None))
    assert firepage.findings(animated_movie(), 1, None, None) == []


def test_the_comparison_holds_the_frame_against_a_screenshot_of_the_stages_shape():
    movie = animated_movie()
    shot = firepage.draw(movie, 1, 4.0, None, None)
    rgb = shot.convertToFormat(shot.Format.Format_RGB888)  # kept: the array reads its memory
    game = np.frombuffer(rgb.constBits(), np.uint8).reshape(rgb.height(), rgb.bytesPerLine())
    game = game[:, : 3 * rgb.width()].reshape(rgb.height(), rgb.width(), 3).copy()
    report = firepage.compare(movie, 1, None, None, game)
    assert report is not None and report.share == 1.0 and len(report.compared) == 1
    assert firepage.compare(movie, 2, None, None, game).share < 1.0
    assert firepage.compare(movie, 1, None, None, game[:, :50]) is None  # not the stage's shape


def test_the_window_lists_the_frames_draws_a_later_one_and_its_dock_checks_the_shown_frame(editor, tmp_path):
    files = ui_files()
    files[MOVIE] = feuwrite.write(animated_movie())
    window = editor(str(make_game(tmp_path, files)))
    window.open_movie(MOVIE)
    assert window.m_frame.count() == 3 and window.frame_number() == 1
    first = window.m_preview.pixmap().toImage()
    window.m_frame.setCurrentIndex(1)
    assert window.frame_number() == 2 and window.m_preview.pixmap().toImage() != first
    window.m_checks.run()
    assert window.m_checks.m_state.text() and window.findings() == []
    assert sources.FLASH == "flash"
    assert window.findings() == []
    window.open_movie(MOVIE)
    window._close_movie()
    assert (
        window.m_frame.count() == 0
        and window.findings() == []
        and window.compare(np.zeros((2, 2, 3), np.uint8)) is None
    )


def test_the_docks_findings_include_the_sources_own_checks_of_the_movie(editor, tmp_path):
    lost = feuread.SEditText(9, TEXT.bounds, TEXT.flags, 77, None, 240, None, None, None, "", "Hi", b"")
    files = ui_files()
    files[MOVIE] = feuwrite.write(one_frame_movie(STag(feuread.DEFINE_EDIT_TEXT, feuwrite.encode_edit_text(lost))))
    window = editor(str(make_game(tmp_path, files)))
    window.open_movie(MOVIE)
    assert [finding.check for finding in window.findings()] == ["font"]
    window.m_checks.run()
    assert window.m_checks.m_list.topLevelItemCount() == 1
