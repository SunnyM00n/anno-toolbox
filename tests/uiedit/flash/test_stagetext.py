"""A text field of the Fire page's stage edited in place: where a field stands in the picture, the pick, and the edit a
commit makes."""

import pytest
from tests.flashui.flashuifakes import TEXT, one_frame_movie, place_bytes
from tests.flashui.test_flashui_render import qt  # noqa: F401  (the fixture)
from tests.othergames.othergamesfakes import MOVIE, make_game, ui_files

from annotoolbox.flashui import textpick
from annotoolbox.formats import feuread, feuwrite
from annotoolbox.formats.feuread import SMatrix, STag

AREA = textpick.STextArea


def test_the_topmost_area_under_the_point_is_picked_and_none_outside():
    below, above = AREA(1, 0, 0, 100, 20), AREA(2, 50, 0, 100, 20)
    assert textpick.area_at([below, above], 60, 5) is above  # the later drawn lies over
    assert textpick.area_at([below, above], 10, 5) is below
    assert textpick.area_at([below, above], 160, 5) is None and textpick.area_at([], 0, 0) is None
    assert textpick.area_at([below], 100, 5) is None  # the right edge is outside


def movie_with_text(matrix: SMatrix | None = None):
    return one_frame_movie(
        STag(feuread.DEFINE_EDIT_TEXT, feuwrite.encode_edit_text(TEXT)),
        STag(feuread.PLACE_OBJECT2, place_bytes(5, 1, matrix=matrix)),
    )


def test_the_renderer_records_the_box_of_every_text_it_draws(qt):  # noqa: F811
    uirender, _ = qt
    _, renderer = uirender.render(movie_with_text(SMatrix(tx=200, ty=100)), scale=2.0)
    (area,) = renderer.m_texts
    assert area.char_id == 5 and (area.left, area.top) == (20.0, 10.0)  # twips 200 and 100 at twice the size
    assert (area.width, area.height) == (200.0, 40.0)  # the field's 100 x 20 px box


def test_a_turned_text_is_recorded_by_the_box_that_holds_it(qt):  # noqa: F811
    uirender, _ = qt
    _, renderer = uirender.render(movie_with_text(SMatrix(0, 1, -1, 0)), scale=1.0)  # a quarter turn
    (area,) = renderer.m_texts
    assert area.height > area.width  # the 100 x 20 box stands up


def test_a_character_drawn_after_its_measure_records_its_text_once(qt):  # noqa: F811
    uirender, _ = qt
    _, renderer = uirender.render(movie_with_text(), owner=5)  # the field is measured first, then drawn
    assert [area.char_id for area in renderer.m_texts] == [5]


@pytest.fixture
def window(editor, tmp_path):
    files = ui_files()
    files[MOVIE] = feuwrite.write(movie_with_text(SMatrix(tx=200, ty=100)))
    opened = editor(str(make_game(tmp_path, files)))
    opened.open_movie(MOVIE)
    return opened


def editor_over(window):
    from annotoolbox.uiedit import textoverlay

    return window.m_preview.findChild(textoverlay.CTextEditor)


def test_a_double_click_on_a_field_opens_the_editor_and_a_commit_changes_its_text(window):
    from annotoolbox.uiedit.flash import stagetext

    assert [area.char_id for area in window.m_texts] == [5]
    area = window.m_texts[0]
    assert stagetext.begin(window, area.left + 2, area.top + 2)
    typing = editor_over(window)
    assert typing is not None and typing.text() == "Hello"
    typing.m_box.setPlainText("Goodbye")
    typing.commit()
    assert feuread.read_edit_text(window.doc.m_defs[5]).text == "Goodbye"
    window.undo()
    assert feuread.read_edit_text(window.doc.m_defs[5]).text == "Hello"


def test_a_commit_of_the_same_text_edits_nothing(window):
    from annotoolbox.uiedit.flash import stagetext

    area = window.m_texts[0]
    stagetext.begin(window, area.left + 1, area.top + 1)
    editor_over(window).commit()
    assert window.m_project.to_json() == window.m_project.m_saved  # nothing was edited
    assert feuread.read_edit_text(window.doc.m_defs[5]).text == "Hello"


def test_a_double_click_where_no_text_stands_opens_nothing_and_says_so(window):
    from annotoolbox.uiedit.flash import stagetext

    assert not stagetext.begin(window, 5000, 5000)
    assert editor_over(window) is None and window.statusBar().currentMessage()


def test_without_a_movie_nothing_opens(editor):
    from annotoolbox.uiedit.flash import stagetext

    assert not stagetext.begin(editor(), 1, 1)
