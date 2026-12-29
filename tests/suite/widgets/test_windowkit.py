"""The core's window kit, standard boxes and canvas view (``suite.widgets.windowkit``, ``suite.widgets.dialogs``,
``suite.widgets.canvasview``), offscreen: Undo and Redo named after their steps, go-to-by-name, the status bar's parts, the
error box with its details, the question with a verb, and the canvas rules."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QDialog, QMainWindow, QMessageBox
from tests import fakegame

from annotoolbox.suite.document.undo import CUndoStack, SCommand
from annotoolbox.suite.widgets import canvasview, dialogs, notify, widgets, windowkit
from annotoolbox.suite.widgets.canvasview import SView


def _step(label: str) -> SCommand:
    return SCommand(label, lambda: None, lambda: None)


def test_undo_and_redo_name_the_step_they_take(qt):
    window = QMainWindow()
    undo, redo = QAction("&Undo", window), QAction("&Redo", window)
    windowkit.label_undo(undo, redo, None)  # no document
    assert (undo.text(), redo.text()) == ("&Undo", "&Redo") and not undo.isEnabled() and not redo.isEnabled()
    stack = CUndoStack()
    stack.push(_step("move Title"))
    stack.push(_step("set Position & Size"))
    windowkit.label_undo(undo, redo, stack)
    assert undo.text() == "&Undo set Position && Size" and undo.isEnabled()  # a label's ampersand is no access key
    assert redo.text() == "&Redo" and not redo.isEnabled()
    stack.undo()
    windowkit.label_undo(undo, redo, stack)
    assert (undo.text(), redo.text()) == ("&Undo move Title", "&Redo set Position && Size") and redo.isEnabled()
    stack.undo()
    assert windowkit.undo_texts(stack) == ("&Undo", "&Redo move Title")


def test_go_to_asks_for_an_item_by_its_name(qt, monkeypatch):
    asked = []

    def choose(dialog) -> int:
        asked.append((dialog.windowTitle(), dialog.m_list.count(), dialog.m_search.placeholderText()))
        dialog.m_search.setText("be")
        dialog.accept()
        return int(QDialog.DialogCode.Accepted)

    names = {"Alpha": 1, "Beta": 2}
    rows = lambda text: [(name, value) for name, value in names.items() if text.lower() in name.lower()]  # noqa: E731
    monkeypatch.setattr(widgets.CListPicker, "exec", choose)
    assert windowkit.go_to(None, "Go to file", rows, "name or GUID") == 2
    assert asked == [("Go to file", 2, "name or GUID")] and windowkit.GO_TO_KEY == "Ctrl+P"
    monkeypatch.setattr(widgets.CListPicker, "exec", lambda dialog: int(QDialog.DialogCode.Rejected))
    assert windowkit.go_to(None, "Go to file", rows) is None


def test_go_to_action_sits_in_a_menu_with_the_shared_key_and_hands_over_the_choice(qt, monkeypatch):
    window = QMainWindow()
    menu = window.menuBar().addMenu("File")
    picked = []
    action = windowkit.go_to_action(window, menu, "Go to", lambda text: [("Beta", 2)], picked.append)
    assert action.shortcut().toString() == windowkit.GO_TO_KEY and action in menu.actions()
    monkeypatch.setattr(windowkit, "go_to", lambda *args: 2)
    action.trigger()
    monkeypatch.setattr(windowkit, "go_to", lambda *args: None)  # cancelled: nothing is handed over
    action.trigger()
    assert picked == [2]


def test_the_status_bar_parts_show_the_problems_and_keep_the_place_of_the_progress(qt):
    window = QMainWindow()
    window.show()
    parts = windowkit.CStatusParts(window)
    assert parts.m_problems.isHidden() and window.findChild(notify.CTaskSlot).isHidden()
    asked = []
    parts.problems_asked.connect(lambda: asked.append(True))
    parts.set_problems(3)
    assert not parts.m_problems.isHidden() and "3" in parts.m_problems.text() and parts.m_problems.accessibleName()
    parts.m_problems.click()
    assert asked == [True]
    parts.set_problems(0)
    assert parts.m_problems.isHidden()
    slot = window.findChild(notify.CTaskSlot)
    assert slot.isHidden()  # no job runs
    bar = window.statusBar()
    order = [bar.children().index(part) for part in (parts.m_problems, slot.parent())]
    assert order == sorted(order)  # problems, then the progress
    window.close()


def test_an_error_box_says_what_why_and_what_to_do_and_keeps_the_technical_text_apart(qt):
    try:
        raise ValueError("value 2**40 does not fit")
    except ValueError as error:
        details = dialogs.error_details(error)
    assert "ValueError: value 2**40 does not fit" in details and "Traceback" in details
    box = dialogs.error_box(
        None, "UI editor", "That edit was not made.", "The number is too large.", "Try another.", details
    )
    assert box.text() == "That edit was not made." and box.detailedText() == details
    assert (
        box.informativeText() == "The number is too large.\n\nTry another." and "Traceback" not in box.informativeText()
    )
    plain = dialogs.error_box(None, "UI editor", "Not saved.", to_do="Free some space.")
    assert plain.informativeText() == "Free some space." and plain.detailedText() == ""


def test_a_question_names_its_verb_and_a_destructive_one_defaults_to_cancel(qt, monkeypatch):
    box, yes = dialogs.confirm_box(None, "Mods", "Remove 3 mods from the folder?", "Remove 3 mods", is_destructive=True)
    texts = [button.text() for button in box.buttons()]
    assert "Remove 3 mods" in texts and "OK" not in texts
    assert box.defaultButton() is not yes and box.escapeButton() is box.defaultButton()  # Enter and Esc both cancel
    mild, go = dialogs.confirm_box(None, "Texts", "Apply the 4 changed lines?", "Apply 4 lines")
    assert mild.defaultButton() is go and mild.escapeButton() is not go
    monkeypatch.setattr(QMessageBox, "exec", lambda box: box.defaultButton().click())
    assert dialogs.confirm(None, "Texts", "Apply?", "Apply") is True
    assert dialogs.confirm(None, "Mods", "Remove?", "Remove", is_destructive=True) is False


def test_a_canvas_fits_zooms_about_a_point_and_pans():
    view = canvasview.fit((1920.0, 1080.0), (1000.0, 600.0))
    assert view.zoom == pytest.approx(0.5) and (view.x, view.y) == pytest.approx(
        (20.0, 30.0)
    )  # centred, 20 px round it
    assert canvasview.to_view(view, (0.0, 0.0)) == pytest.approx((20.0, 30.0))
    assert canvasview.to_content(view, (500.0, 300.0)) == pytest.approx((960.0, 540.0))
    closer = canvasview.zoom_about(view, (500.0, 300.0), 2.0)
    assert closer.zoom == 2.0 and canvasview.to_content(closer, (500.0, 300.0)) == pytest.approx((960.0, 540.0))
    assert canvasview.zoom_about(view, (0.0, 0.0), 99.0).zoom == canvasview.ZOOM_MAX
    assert canvasview.zoom_about(view, (0.0, 0.0), 0.0).zoom == canvasview.ZOOM_MIN
    notch = canvasview.wheel(view, (100.0, 100.0), is_in=True)
    assert notch.zoom == pytest.approx(0.5 * canvasview.WHEEL_STEP)
    assert canvasview.wheel(notch, (100.0, 100.0), is_in=False).zoom == pytest.approx(0.5)
    assert canvasview.pan(view, (5.0, -7.0)) == SView(view.zoom, view.x + 5.0, view.y - 7.0)
    tiny = canvasview.fit((10.0, 10.0), (1000.0, 600.0))
    assert tiny.zoom == canvasview.ZOOM_MAX  # never closer than the limit, unless the caller lifts it
    assert canvasview.fit((10.0, 10.0), (1000.0, 600.0), high=1000.0).zoom == pytest.approx(56.0)
    assert (
        canvasview.fit((0.0, 0.0), (100.0, 100.0)).zoom == canvasview.ZOOM_MAX
    )  # nothing to show: no division by zero


def test_the_kept_datas_status_line_and_its_settings_tab_are_reachable(qt, tmp_path):
    from PySide6.QtCore import qInstallMessageHandler
    from PySide6.QtWidgets import QLabel

    from annotoolbox.suite.settings import CSettings
    from annotoolbox.suite.shell import settingsdialog, shell, storagepage

    settings = CSettings(workspace=str(tmp_path / "ws"))
    window = QMainWindow()
    windowkit.progress_place(window)  # as the shell makes it, before its fixed parts
    always, shaders = QLabel("link"), QLabel("shaders")
    window.statusBar().addPermanentWidget(always)  # a part that is always there, as the shell's live link
    window.statusBar().addWidget(shaders)  # an ordinary part on the left, as the shader clean-up's line
    said = []
    before = qInstallMessageHandler(lambda _kind, _context, message: said.append(message))
    try:
        status = shell.attach_cache(window, settings, should_start=False)
    finally:
        qInstallMessageHandler(before)
    assert not [message for message in said if "QStatusBar" in message]  # no "Index out of range"
    entries = [action.text() for menu in window.menuBar().actions() for action in menu.menu().actions()]
    assert any("unused" in text.lower() for text in entries)  # Remove unused files (Tools in the Toolbox's window)
    place = windowkit.progress_place(window)
    assert windowkit.progress_place(window) is place  # one place, however often it is asked for
    slot = place.findChild(notify.CTaskSlot)
    assert slot is not None and slot.isHidden()  # nothing runs: no line
    window.resize(900, 300)
    window.show()
    # the job counts as running for a while at once: the slot shows after IN_PLACE_S of real time
    started = slot.m_tasks.m_clock()
    slot.m_tasks.m_clock = lambda: started + 3600.0
    status._progress("anno117", 0, 3, False)

    def placed() -> bool:  # the status bar lays its parts out in a later event, as late as a loaded machine is
        qt.processEvents()
        at = slot.mapTo(window, slot.rect().topLeft()).x()
        fixed = always.mapTo(window, always.rect().topLeft()).x()
        return slot.isVisible() and shaders.geometry().right() < at < fixed

    assert fakegame.wait_for(placed, 10.0)  # right of the ordinary parts, before the fixed ones
    window.close()
    dialog = settingsdialog.CSettingsDialog(settings)
    titles = [dialog.m_tabs.tabText(index) for index in range(dialog.m_tabs.count())]
    page = dialog.m_tabs.widget(len(titles) - 1)
    holds = isinstance(page, storagepage.CStoragePage) or page.findChild(storagepage.CStoragePage) is not None
    assert titles[-1] == "Storage" and holds  # the kept data's page, last
    dialog.m_tabs.setCurrentIndex(len(titles) - 1)
    assert (
        dialog.m_tabs.currentWidget() is dialog.m_storage and "interface_size" in dialog.values()
    )  # the rest still reads
    dialog.close()


def test_a_part_is_placed_for_progress_without_a_place_made_ahead_and_keeps_its_visibility(qt):
    from PySide6.QtCore import qInstallMessageHandler
    from PySide6.QtWidgets import QLabel

    window = QMainWindow()
    bar = window.statusBar()
    ordinary, running, idle = QLabel("left"), QLabel("running"), QLabel("idle")
    for part in (ordinary, running, idle):
        bar.addWidget(part)
    idle.hide()
    said = []
    before = qInstallMessageHandler(lambda _kind, _context, message: said.append(message))
    try:
        windowkit.to_progress_place(window, running)
        windowkit.to_progress_place(window, idle)
    finally:
        qInstallMessageHandler(before)
    assert said == [] and not running.isHidden() and idle.isHidden()
    place = windowkit.progress_place(window)
    assert place.isAncestorOf(running) and place.isAncestorOf(idle) and not place.isAncestorOf(ordinary)
