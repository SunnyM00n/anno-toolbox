"""The core's window kit, standard boxes and canvas view (``suite.windowkit``, ``suite.dialogs``,
``suite.canvasview``), offscreen: Undo and Redo named after their steps, go-to-by-name, the status bar's parts, the
error box with its details, the question with a verb, and the canvas rules."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QDialog, QMainWindow, QMessageBox

from annotoolbox.suite import canvasview, dialogs, widgets, windowkit
from annotoolbox.suite.canvasview import SView
from annotoolbox.suite.undo import CUndoStack, SCommand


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


def test_the_status_bar_parts_show_the_problems_and_a_running_job(qt):
    window = QMainWindow()
    window.show()
    parts = windowkit.CStatusParts(window)
    assert parts.m_problems.isHidden() and parts.m_progress.isHidden() and parts.m_stop.isHidden()
    asked, stopped = [], []
    parts.problems_asked.connect(lambda: asked.append(True))
    parts.set_problems(3)
    assert not parts.m_problems.isHidden() and "3" in parts.m_problems.text() and parts.m_problems.accessibleName()
    parts.m_problems.click()
    assert asked == [True]
    parts.set_problems(0)
    assert parts.m_problems.isHidden()
    parts.start("Laying out…")
    assert not parts.m_progress.isHidden() and parts.m_stop.isHidden()  # nothing to stop it with: no button
    parts.start("Reading the files…", lambda: stopped.append(True))
    parts.m_stop.click()
    assert stopped == [True] and parts.m_progress.text() == "Reading the files…"
    parts.finish()
    parts.m_stop.click()  # after the job: nothing to stop
    assert stopped == [True] and parts.m_progress.isHidden() and parts.m_stop.isHidden()
    bar = window.statusBar()
    order = [bar.children().index(part) for part in (parts.m_problems, parts.m_progress, parts.m_stop)]
    assert order == sorted(order)  # problems, then the progress, then its Stop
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


def test_an_apps_own_game_box_shows_only_while_the_app_stands_alone(qt):
    from PySide6.QtWidgets import QComboBox, QLabel, QStackedWidget, QToolBar

    window = QMainWindow()
    bar = QToolBar(window)
    window.addToolBar(bar)
    parts = [bar.addWidget(QLabel("Game")), bar.addWidget(QComboBox())]
    choice = windowkit.CCentralChoice(window, parts)
    assert all(part.isVisible() for part in parts)  # a window of its own: the box is the way to choose
    shell = QStackedWidget()
    shell.addWidget(window)  # a page of the Toolbox now: File > Open game is the one place
    shell.show()
    qt.processEvents()
    assert not window.isWindow() and not any(part.isVisible() for part in parts)
    window.setParent(None)
    choice.apply()
    assert all(part.isVisible() for part in parts)
    shell.close()


def test_a_view_bar_shows_view_entries_as_buttons_and_submenus_as_menu_buttons(qt):
    from PySide6.QtWidgets import QToolButton

    window = QMainWindow()
    view = window.menuBar().addMenu("&View")
    pressed = []
    frame = view.addAction("Frame the model", lambda: pressed.append("frame"))
    lods = view.addMenu("&Level of detail")
    lods.addAction("LOD 0")
    bar = windowkit.view_bar(window, "viewerViewBar", "View", (frame, lods))
    assert bar.objectName() == "viewerViewBar" and not bar.isMovable() and frame in bar.actions()
    buttons = [button for button in bar.findChildren(QToolButton) if button.menu() is lods]
    assert len(buttons) == 1 and buttons[0].text() == "Level of detail"  # no access key's ampersand on the button
    bar.widgetForAction(frame).click()
    assert pressed == ["frame"] and frame in view.actions() and lods.menuAction() in view.actions()  # still in the menu


def test_the_kept_datas_status_line_and_its_settings_tab_are_reachable(qt, tmp_path):
    from PySide6.QtCore import qInstallMessageHandler
    from PySide6.QtWidgets import QLabel

    from annotoolbox.suite import settingsdialog, shell, storagepage
    from annotoolbox.suite.settings import CSettings

    settings = CSettings(workspace=str(tmp_path / "ws"))
    window = QMainWindow()
    windowkit.progress_place(window)  # as the shell makes it, before its fixed parts
    always, shaders = QLabel("link"), QLabel("shaders")
    window.statusBar().addPermanentWidget(always)  # a part that is always there, as the shell's game link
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
    line = status.m_label
    place = windowkit.progress_place(window)
    assert place.isAncestorOf(line) and line.isHidden()  # in the bar's place for progress; nothing runs: no line
    assert windowkit.progress_place(window) is place  # one place, however often it is asked for
    window.resize(900, 300)
    window.show()
    line.setText("Reading the game's files…")
    line.show()
    qt.processEvents()
    at = line.mapTo(window, line.rect().topLeft()).x()
    fixed = always.mapTo(window, always.rect().topLeft()).x()
    assert line.isVisible() and shaders.x() < window.width() / 2 < at < fixed  # right, before the fixed parts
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
