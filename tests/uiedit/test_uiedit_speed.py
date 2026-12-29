"""The UI editor's window lays out off its thread (uiedit/uiwindow): edits, undos, opens and view switches asked for
during a layout wait for it, and a file is decoded off the window's thread. The kept results: uiengine/test_memo."""

from __future__ import annotations

import threading

from tests.uiedit.uieditfakes import INNER, open_scene, settle_window, title_element

from annotoolbox.formats import phoenixfields as fields
from annotoolbox.uiengine import designpick, elements, layout, uidoc


def _matrices(frame: layout.SFrame) -> list[tuple]:
    return [i.matrix for i in frame.items]


def _text_at(window) -> tuple[float, float]:
    return next(layout.apply(i.matrix, 0, 0) for i in window.m_frame.items if i.kind == "text")


def test_the_window_lays_out_off_its_thread_and_edits_wait_for_it(window):
    open_scene(window, "composed")
    assert window._m_is_placing and window.m_frame is None  # the layout runs; the window answers meanwhile
    window._edit(lambda d: d.move(title_element(window).node, (5.0, 650.0, 0.0)))
    assert window._m_queued and not window.doc.dirty  # the edit waits: the layout reads the file
    settle_window(window)
    assert window.doc.dirty and _text_at(window) == (5.0, 650.0)  # made, and the preview shows it


def test_an_edit_and_its_undo_during_a_layout_leave_the_file_and_the_preview_as_they_were(window):
    open_scene(window, "composed")
    settle_window(window)
    original, at = window.doc.to_bytes(), _text_at(window)
    window._redraw()  # a layout runs (a sample changed, say)
    window._edit(lambda d: d.move(title_element(window).node, (5.0, 650.0, 0.0)))
    window.undo()
    window.redo()
    window.undo()
    assert len(window._m_queued) == 4
    settle_window(window)
    assert not window.doc.dirty and window.doc.to_bytes() == original and _text_at(window) == at


def test_an_edit_waiting_for_a_layout_is_made_in_its_file_when_another_opens(window):
    open_scene(window, "composed")
    window._edit(lambda d: d.move(title_element(window).node, (5.0, 650.0, 0.0)))
    window.open_file(INNER)  # waits behind the edit: the edit names the scene's elements
    assert window.doc.m_key == "composed"
    settle_window(window)
    assert window.doc.m_key == INNER and window.m_docs["composed"].dirty and not window.doc.dirty
    open_scene(window, "composed")
    settle_window(window)
    assert _text_at(window) == (5.0, 650.0)


def test_an_edit_asked_for_while_an_open_waits_is_made_in_the_file_shown_then(window):
    open_scene(window, "composed")
    title = title_element(window).node
    window._edit(lambda d: d.move(title, (5.0, 650.0, 0.0)))
    window.open_file(INNER)  # waits behind the edit
    window._edit(lambda d: d.move(title, (6.0, 660.0, 0.0)))  # the scene is still the file shown: it is for the scene
    settle_window(window)
    assert window.doc.m_key == INNER and not window.doc.dirty
    assert tuple(fields.get(title, "Position"))[:2] == (6.0, 660.0)  # made, not dropped as if its file were closed


def test_moves_waiting_for_a_layout_add_up(window):
    open_scene(window, "composed")
    settle_window(window)
    title, path = title_element(window).node, designpick.own_path(title_element(window))
    x, y, _z = layout.vector(fields.get(title, "Position"), (0.0, 0.0, 0.0))
    window._redraw()  # a layout runs
    window._moved(path, 5.0, 1.0)
    window._moved(path, 5.0, 1.0)  # each reads the position when it is made, not when it was asked for
    settle_window(window)
    assert tuple(fields.get(title, "Position"))[:2] == (x + 10.0, y + 2.0)


def test_a_view_switch_during_a_layout_is_taken_by_the_next_one(window):
    open_scene(window, "composed")
    window._design(False)
    window._design(True)
    window._design(False)  # the running layout keeps the switches it began with
    assert window.m_ctx.m_is_design_view is True and window._m_view == {"is_design_view": False}
    settle_window(window)
    assert window.m_ctx.m_is_design_view is False and window.m_ctx.m_epoch == window.m_ctx.conditions()


def test_a_file_is_decoded_off_the_windows_thread_and_the_one_asked_for_last_is_shown(window, monkeypatch):
    real, readers = uidoc.phoenixread.load, []

    def load(data, schema):
        readers.append(threading.current_thread())
        return real(data, schema)

    monkeypatch.setattr(uidoc.phoenixread, "load", load)
    window.open_file("composed")
    window.open_file(INNER)  # asked for before the first one is shown
    settle_window(window)
    assert readers and all(t is not threading.main_thread() for t in readers)
    assert window.doc.m_key == INNER and set(window.m_docs) == {INNER}


def test_an_edit_of_a_file_the_scene_placed_before_it_was_opened_shows_in_the_scene(window):
    """The scene's kept results read the game's decoded tree of a file; opening it gives the file a tree of its own,
    whose edits the scene must show (through the files that place it, kept too)."""
    open_scene(window, "composed")
    settle_window(window)
    before = _matrices(window.m_frame)
    open_scene(window, INNER)
    settle_window(window)
    picture = next(e for e in elements.tree(window.doc.m_root).walk() if e.kind == "image")
    window._edit(lambda d: d.set_field(picture.node, "Scale", (2.0, 2.0, 1.0)))
    window.open_file("composed")
    settle_window(window)
    assert _matrices(window.m_frame) != before
