"""Play mode on the old interface's page: the stage's mouse events reach the dialog and the picture changes."""

import pytest
from tests.guiold.guioldfakes import node_of, window

from annotoolbox.sources import gametree

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

DIALOG = "data/config/gui/menu/page.dlg"
SCRIPT = "MainMenuUtils.ButtonScaleUp(arg.Sender);"


def install(tmp_path):
    button = window("BUTTON", "B", 10, 10, 200, 100,
                    "<SCALEX>0.8</SCALEX><TOOLTIP><TEXT>7</TEXT></TOOLTIP>", {"MouseEnter": SCRIPT})  # fmt: skip
    path = tmp_path / DIALOG
    path.parent.mkdir(parents=True)
    path.write_text(window("FRAME", "F", 0, 0, 400, 300, button), encoding="utf-8")
    texts = tmp_path / "data/loca/eng/txt/tt.txt"
    texts.parent.mkdir(parents=True)
    texts.write_bytes("# t\n10000007=A hint\n".encode("utf-16"))
    return gametree.loose_tree(tmp_path)


def page_of(tmp_path):
    from annotoolbox.uiedit.oldstage import COldGuiPage

    page = COldGuiPage(install(tmp_path))
    page.m_is_synchronous = True
    page.m_stage.resize(640, 512)
    page.open(DIALOG)
    return page


def send(stage, kind, position, button=Qt.MouseButton.NoButton):
    event = QMouseEvent(kind, position, position, button, button, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(stage, event)


def place_of(stage, node):
    zoom, offset_x, offset_y = stage._scale()
    x, y, width, height = node.rect
    return QPointF(offset_x + (x + width / 2) * zoom, offset_y + (y + height / 2) * zoom)


def test_play_mode_takes_the_mouse_and_design_mode_gives_the_dialog_back(qt, tmp_path):
    page = page_of(tmp_path)
    stage = page.m_stage
    picked = []
    stage.picked.connect(picked.append)
    page.set_play(True)
    clock = [0.0]
    page.m_play.m_now_ms = lambda: clock[0]
    button = node_of(page.m_root, "B")
    send(stage, QEvent.Type.MouseMove, place_of(stage, button))
    assert page.m_play.m_timer.isActive()
    clock[0] = 600.0
    page.m_play.step()
    assert float(button.props["SCALEX"]) == 1.0
    assert page.m_play.m_session.tooltip(clock[0]).text == "A hint"
    assert not stage.grab().isNull()
    send(stage, QEvent.Type.MouseButtonPress, place_of(stage, button), Qt.MouseButton.LeftButton)
    send(stage, QEvent.Type.MouseButtonRelease, place_of(stage, button), Qt.MouseButton.LeftButton)
    assert picked == []
    page.set_play(False)
    assert button.props["SCALEX"] == "0.8" and stage.m_play is None and not page.m_play.m_timer.isActive()
    send(stage, QEvent.Type.MouseButtonPress, place_of(stage, button), Qt.MouseButton.LeftButton)
    assert [node.name for node in picked] == ["B"]


def menu_install(tmp_path):
    """Two main menu pages: home's button pushes the options page, whose button pops it again."""
    pages = {
        "main_menu_00_home": ("GO", {"Click": "GetMainMenu():PushMainMenuPage(MainMenu.OPTIONS);"}),
        "main_menu_options": ("BACK", {"Click": "GetMainMenu():PopMainMenuPage();"}),
    }
    for name, (button, events) in pages.items():
        path = tmp_path / f"data/config/gui/menu/{name}.dlg"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(window("FRAME", name, 0, 0, 400, 300, window("BUTTON", button, 10, 10, 200, 100, "", events)),
                        encoding="utf-8")  # fmt: skip
    return gametree.loose_tree(tmp_path)


def test_the_main_menu_pages_go_forward_and_back_by_the_dialogs_own_calls(qt, tmp_path):
    from annotoolbox.uiedit.oldstage import COldGuiPage

    page = COldGuiPage(menu_install(tmp_path))
    page.m_is_synchronous = True
    page.m_stage.resize(640, 512)
    home = "data/config/gui/menu/main_menu_00_home.dlg"
    page.open(home)
    page.set_play(True)
    stage = page.m_stage

    def click(name):
        where = place_of(stage, node_of(page.m_root, name))
        send(stage, QEvent.Type.MouseMove, where)
        send(stage, QEvent.Type.MouseButtonPress, where, Qt.MouseButton.LeftButton)
        send(stage, QEvent.Type.MouseButtonRelease, where, Qt.MouseButton.LeftButton)

    click("GO")
    assert page.m_pages.m_pages == [home, "data/config/gui/menu/main_menu_options.dlg"]
    assert [node.name for node in page.m_root.children] == ["BACK"] and page.m_is_playing
    click("BACK")
    assert page.m_pages.m_pages == [home] and page.m_root.widget.path_id == "main_menu_00_home"
    page._open_listed(home)  # a file picked in the list starts a stack of its own
    assert page.m_pages is None


def test_a_page_called_fades_in_and_the_keys_that_leave_it_wait_for_the_fade(qt, tmp_path, monkeypatch):
    from annotoolbox.uiedit.oldstage import COldGuiPage

    page = COldGuiPage(menu_install(tmp_path))
    page.m_is_synchronous = True
    page.m_stage.resize(640, 512)
    page.open("data/config/gui/menu/main_menu_00_home.dlg")
    page.set_play(True)
    clock = [1000.0]
    page.m_play.m_now_ms = lambda: clock[0]
    where = place_of(page.m_stage, node_of(page.m_root, "GO"))
    send(page.m_stage, QEvent.Type.MouseMove, where)
    send(page.m_stage, QEvent.Type.MouseButtonPress, where, Qt.MouseButton.LeftButton)
    send(page.m_stage, QEvent.Type.MouseButtonRelease, where, Qt.MouseButton.LeftButton)
    assert page.m_pages.m_changed_ms == 1000.0 and page.m_play.m_timer.isActive()  # the fade runs from when it showed
    seen = []
    monkeypatch.setattr(page.m_play.m_session, "key", lambda name, *args: seen.append(name))
    assert page.m_play.key(int(Qt.Key.Key_Escape)) is True and seen == []  # taken, and does nothing
    assert page.m_play.key(int(Qt.Key.Key_Tab)) is True and seen == ["Tab"]
    assert not page.m_stage.grab().isNull()  # drawn while fading, no error
    clock[0] = 1500.0
    page.m_play.key(int(Qt.Key.Key_Escape))
    assert seen == ["Tab", "Escape"]


def test_the_stage_hands_the_right_button_the_wheel_and_the_keys_to_the_dialog(qt, tmp_path):
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QKeyEvent, QWheelEvent

    page = page_of(tmp_path)
    stage = page.m_stage
    page.set_play(True)
    session = page.m_play.m_session
    where = place_of(stage, node_of(page.m_root, "B"))
    send(stage, QEvent.Type.MouseMove, where)
    send(stage, QEvent.Type.MouseButtonPress, where, Qt.MouseButton.RightButton)
    assert session.look(node_of(page.m_root, "B"), 0).state == "Rightclick"
    send(stage, QEvent.Type.MouseButtonRelease, where, Qt.MouseButton.RightButton)
    assert session.look(node_of(page.m_root, "B"), 0).state == "Normal+MouseOver"
    wheel = QWheelEvent(where, where, QPoint(), QPoint(0, 120), Qt.MouseButton.NoButton,
                        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)  # fmt: skip
    QApplication.sendEvent(stage, wheel)
    assert wheel.isAccepted()
    tab = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Tab, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(stage, tab)
    assert tab.isAccepted() and not stage.focusNextPrevChild(True)
    assert not page.m_play.key(Qt.Key.Key_F5)  # a key the dialog has no use for goes on to Qt
    page.set_play(False)
    assert stage.focusPolicy() == Qt.FocusPolicy.NoFocus


def test_a_file_opened_in_play_mode_is_played(qt, tmp_path):
    page = page_of(tmp_path)
    page.set_play(True)
    first = page.m_play.m_session
    page.open(DIALOG)
    assert page.m_play.m_session is not None and page.m_play.m_session is not first
    assert page.m_stage.m_play is page.m_play


def test_the_old_pages_window_has_the_switch_and_a_game_opens_with_it(qt, tmp_path):
    from annotoolbox.uiedit.oldpage import COldWindow

    class Settings:
        apps: dict = {}
        project = str(tmp_path / "project")  # the page reads the project's kept edits

    window_ = COldWindow(Settings())
    assert window_.design_mode_action.isChecked() and not window_.play_mode_action.isChecked()
    window_.play_mode_action.trigger()
    assert window_.play_mode_action.isChecked()
    window_._opened("anno2070", install(tmp_path))
    assert window_.m_page.m_is_playing
    window_.design_mode_action.trigger()
    assert not window_.m_page.m_is_playing
