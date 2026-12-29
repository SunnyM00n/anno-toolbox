"""The island editor's command bar, tool palette, tool-options bar and viewport bar in the window: every command has its
home there, the tool keys select the tools, and the bars follow the tool."""

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QMenu
from tests.editor.editorfakes import desktop_window, open_fake_island

from annotoolbox.editor import modes, toolitems
from annotoolbox.infra.i18n import tr
from annotoolbox.suite.shell import centralmenu, commandbar, commands

SUBMENUS = {
    "layers": "islands.layers",
    "rendering": "common.menu.rendering",
    "performance": "islands.menu.performance",
    "target": "islands.menu.save_as",
}  # the path words of an item -> the string id of the submenu's title


def menu_paths(window) -> dict[int, list[str]]:
    """Every action of the window's menus by identity -> the titles above it (plain, lower case)."""
    found: dict[int, list[str]] = {}

    def walk(menu: QMenu, trail: list[str]) -> None:
        for action in menu.actions():
            found.setdefault(id(action), trail)
            if action.menu() is not None:
                walk(action.menu(), [*trail, centralmenu.plain(action.text()).lower()])

    for top in window.menuBar().actions():
        if top.menu() is not None:
            walk(top.menu(), [centralmenu.plain(top.text()).lower()])
    return found


def title_of(word: str) -> str:
    return centralmenu.plain(tr(SUBMENUS[word])).lower() if word in SUBMENUS else word


def test_every_command_is_where_its_home_says(tmp_path):
    qt, window = desktop_window(tmp_path)
    items = toolitems.items_for(window.m_app.m_games, modes.game_tools(window.m_app.m_games))
    paths = menu_paths(window)
    for item in items:
        where = f"{item.id} ({item.home})"
        if item.home == toolitems.PALETTE:
            assert window.m_actions[item.id] in window.m_palette.actions(), where
        elif item.home == toolitems.OPTIONS:
            for tool in item.at:
                row = window.m_options.m_pages.widget(window.m_options.m_tools[tool])
                if item.kind in ("spin", "combo"):
                    assert any(row.isAncestorOf(widget) for widget in window.m_options.m_fields[item.id]), where
                else:
                    assert window.m_actions[item.id] in row.actions(), where
        elif item.home == toolitems.VIEWPORT:
            assert window.m_viewbar.m_goto is not None, where
        elif item.kind == "combo":  # a choice: radio entries in a submenu of its menu
            trail = paths[id(window.m_target_actions[0])]
            assert trail == [*item.at[:-1], title_of(item.at[-1])] and len(window.m_target_actions) == len(item.choices)
        else:
            assert paths.get(id(window.m_actions[item.id])) == [title_of(word) for word in item.at], where
    window.close()


def test_the_commands_the_shell_shows_in_its_command_bar_carry_the_keys_it_picks_them_by(tmp_path):
    qt, window = desktop_window(tmp_path)
    wanted = {commands.normalize_key(key) for key in commandbar.PRIMARY_KEYS}
    for item in toolitems.ITEMS:
        if item.home == toolitems.BAR:
            keys = {commands.normalize_key(key.toString()) for key in window.m_actions[item.id].shortcuts()}
            assert keys & wanted, f"{item.id}: the command bar would not show it"
    window.close()


def key_press(window, letter: str) -> None:
    key = getattr(Qt.Key, f"Key_{letter}")
    window.m_view.keyPressEvent(QKeyEvent(QKeyEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier, letter))


def test_the_tool_keys_pick_their_tools_and_the_palette_follows(tmp_path):
    qt, window = desktop_window(tmp_path)
    open_fake_island(window)
    allowed = window.m_doc.m_modes["tools"]
    assert {"select", "height", "paint", "water", "place", "spray", "forest"} <= allowed != set(modes.TOOLS)
    for tool, letter in modes.TOOL_LETTERS.items():
        key_press(window, "S")  # back to Select
        key_press(window, letter)
        if tool in allowed:
            assert window.m_view.m_tool == tool, letter
            assert window.m_actions[modes.palette_action(tool)].isChecked(), letter
        else:  # a tool the island does not offer stays out: the view keeps its tool, the palette its button
            assert window.m_view.m_tool == "select" and not window.m_actions[modes.palette_action(tool)].isEnabled()
    window.close()


def test_every_tool_tip_names_the_tools_key(tmp_path):
    qt, window = desktop_window(tmp_path)
    for tool, letter in modes.TOOL_LETTERS.items():
        assert f"({letter})" in window.m_actions[modes.palette_action(tool)].toolTip(), tool
    window.close()


def test_the_palette_button_picks_its_tool_and_the_options_bar_shows_that_tools_row(tmp_path):
    qt, window = desktop_window(tmp_path)
    open_fake_island(window)
    options = window.m_options
    assert options.m_pages.currentIndex() == options.m_tools["select"]  # Select: the gizmo and the selection's commands
    window.m_actions["pick_height"].trigger()
    assert window.m_view.m_tool == "height" and options.m_pages.currentIndex() == options.m_tools["height"]
    window.m_actions["tool_ramp"].trigger()  # a variant in the options bar: the same tool, another brush
    assert window.m_view.m_brush["mode"] == "ramp" and window.m_actions["pick_height"].isChecked()
    window.m_actions["pick_paint"].trigger()
    assert not window.m_actions["tool_ramp"].isChecked() and options.m_pages.currentIndex() == options.m_tools["paint"]
    window.close()


def test_camera_mode_field_of_view_and_speed_are_in_the_viewport_bar_and_not_in_the_status_bar(tmp_path):
    from PySide6.QtWidgets import QComboBox, QSlider

    qt, window = desktop_window(tmp_path)
    open_fake_island(window)
    bar = window.m_viewbar
    bar.m_camera_mode.setCurrentIndex(1)
    assert window.m_view.m_camera_mode == "fly"
    bar.m_speed.setValue(2.0)
    assert window.m_view.m_speed == 2.0 and window.m_view.m_camera.m_speed == 2.0
    assert not window.statusBar().findChildren(QComboBox) and not window.statusBar().findChildren(QSlider)
    bar.m_goto.setText("10 10")
    bar.m_goto.returnPressed.emit()  # Go to: the camera flies there
    assert window.m_view.m_camera.m_target is not None
    window.close()


def mouse(window, kind, point, button=Qt.MouseButton.LeftButton, modifiers=Qt.KeyboardModifier.NoModifier):
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtGui import QMouseEvent

    events = {
        "press": QEvent.Type.MouseButtonPress,
        "move": QEvent.Type.MouseMove,
        "release": QEvent.Type.MouseButtonRelease,
    }
    held = button if kind != "release" else Qt.MouseButton.NoButton
    position = QPointF(point)
    event = QMouseEvent(events[kind], position, position, button, held, modifiers)
    getattr(
        window.m_view, {"press": "mousePressEvent", "move": "mouseMoveEvent", "release": "mouseReleaseEvent"}[kind]
    )(event)


def drag(window, start, end, button=Qt.MouseButton.LeftButton, modifiers=Qt.KeyboardModifier.NoModifier):
    mouse(window, "press", start, button, modifiers)
    mouse(window, "move", end, button, modifiers)
    mouse(window, "release", end, button, modifiers)


def test_a_left_drag_in_select_draws_a_box_that_selects_the_objects_inside_and_leaves_the_camera_still(tmp_path):
    from PySide6.QtCore import QPoint

    qt, window = desktop_window(tmp_path)
    open_fake_island(window)
    view = window.m_view
    view.resize(640, 480)
    entries = [entry for entry in view.m_session.m_entries if entry.kind != "tree" and entry.shown]
    assert entries
    x, y, _ = view.project(view.to_view(entries[0].position))
    before = (view.m_camera.m_yaw_rad, view.m_camera.m_pitch_rad, tuple(view.m_camera.m_target))
    drag(window, QPoint(int(x) - 30, int(y) - 30), QPoint(int(x) + 30, int(y) + 30))
    assert entries[0] in view.m_group.m_selection.entries and view.m_selected is not None
    assert (view.m_camera.m_yaw_rad, view.m_camera.m_pitch_rad, tuple(view.m_camera.m_target)) == before
    assert not view._band().isVisible()
    drag(window, QPoint(2, 2), QPoint(8, 8))  # a box over nothing selects nothing
    assert not view.m_group.m_selection.entries
    drag(window, QPoint(int(x) - 30, int(y) - 30), QPoint(int(x) + 30, int(y) + 30))
    drag(window, QPoint(2, 2), QPoint(8, 8), modifiers=Qt.KeyboardModifier.ShiftModifier)  # Shift adds: it keeps them
    assert entries[0] in view.m_group.m_selection.entries
    window.close()


def test_the_middle_button_and_alt_with_the_left_button_orbit_and_shift_with_the_middle_button_pans(tmp_path):
    from PySide6.QtCore import QPoint

    qt, window = desktop_window(tmp_path)
    open_fake_island(window)
    view = window.m_view
    view.resize(640, 480)

    def moved(button, modifiers=Qt.KeyboardModifier.NoModifier):
        before = (view.m_camera.m_yaw_rad, view.m_camera.m_pitch_rad, tuple(view.m_camera.m_target))
        drag(window, QPoint(300, 200), QPoint(360, 230), button, modifiers)
        return (view.m_camera.m_yaw_rad, view.m_camera.m_pitch_rad), tuple(view.m_camera.m_target) != before[2], before

    (yaw_pitch, pan, before) = moved(Qt.MouseButton.MiddleButton)
    assert yaw_pitch != before[:2] and not pan
    (yaw_pitch, pan, before) = moved(Qt.MouseButton.LeftButton, Qt.KeyboardModifier.AltModifier)
    assert yaw_pitch != before[:2] and not pan
    (yaw_pitch, pan, before) = moved(Qt.MouseButton.MiddleButton, Qt.KeyboardModifier.ShiftModifier)
    assert pan and yaw_pitch == before[:2]
    (yaw_pitch, pan, before) = moved(Qt.MouseButton.RightButton)  # Select: the right button still pans
    assert pan and yaw_pitch == before[:2]
    window.m_actions["pick_place"].trigger()
    (yaw_pitch, pan, before) = moved(Qt.MouseButton.LeftButton)  # the other tools keep the left button's orbit
    assert yaw_pitch != before[:2]
    window.close()


def test_f1_and_the_help_menu_open_the_keyboard_page_with_every_tool_key(qt, tmp_path):
    from PySide6.QtWidgets import QTextBrowser

    from annotoolbox.editor.desktop import desktopkeys

    qt, window = desktop_window(tmp_path)
    assert window.m_help_key.key().toString() == "F1"
    window.m_help_key.activated.emit()
    dialog = window.m_keys_dialog
    assert dialog.isVisible() and dialog.windowTitle() == tr("islands.keys.title")
    text = dialog.findChild(QTextBrowser).toPlainText()
    for letter in modes.TOOL_LETTERS.values():
        assert letter in text
    sections = desktopkeys.rows({tool: tool for tool in modes.TOOLS})
    assert all(keys and what for _title, entries in sections for keys, what in entries)  # every row has both halves
    dialog.close()
    help_menu = [
        a for a in window.menuBar().actions() if a.menu() and "F1" in "".join(x.text() for x in a.menu().actions())
    ]
    assert help_menu, "Help names the key"
    window.close()


def test_a_checked_tool_button_shows_a_bar_and_not_only_a_fill(tmp_path):
    from PySide6.QtWidgets import QToolButton

    from annotoolbox.editor.desktop import desktoptools

    qt, window = desktop_window(tmp_path)
    window.resize(900, 600)
    window.show()
    button = window.m_palette.widgetForAction(window.m_actions["pick_select"])
    window.m_actions["pick_select"].setEnabled(True)
    marks = button.findChildren(desktoptools.CCheckMark)
    assert len(marks) == 1 and marks[0].geometry() == button.rect()  # laid over the whole button
    for bar in [
        window.m_palette,
        *(window.m_options.m_pages.widget(k) for k in range(1, window.m_options.m_pages.count())),
    ]:
        assert all(b.findChildren(desktoptools.CCheckMark) for b in bar.findChildren(QToolButton))
    shot = button.grab().toImage()
    window.m_actions["pick_select"].setChecked(True)
    checked = button.grab().toImage()
    window.m_actions["pick_select"].setChecked(False)
    unchecked = button.grab().toImage()
    mark = desktoptools.CCheckMark.BAR_PX
    left = [checked.pixelColor(1, y) for y in range(checked.height() // 2 - 3, checked.height() // 2 + 3)]
    assert all(c == left[0] for c in left) and left[0] != unchecked.pixelColor(1, checked.height() // 2)
    assert mark and shot.size() == checked.size()
    window.close()


def test_a_tool_row_is_named_and_not_part_of_the_windows_saved_state(tmp_path):
    from PySide6.QtCore import QByteArray
    from PySide6.QtWidgets import QToolBar

    qt, window = desktop_window(tmp_path)
    rows = window.m_options.findChildren(QToolBar)
    assert rows and all(r.objectName().startswith("islandsOptions_") for r in rows)
    assert not set(rows) & set(window.findChildren(QToolBar, options=Qt.FindChildOption.FindDirectChildrenOnly))
    state = window.saveState(1)
    assert isinstance(state, QByteArray) and window.restoreState(state, 1)
    window.close()


def test_no_stale_tab_strip_floats_over_the_view_beside_the_whole_groups_strip(tmp_path):
    from PySide6.QtWidgets import QTabBar

    from annotoolbox.editor.desktop import desktopstrips

    qt, window = desktop_window(tmp_path)
    window.resize(1400, 900)
    window.show()
    for _ in range(20):  # a few turns of the event loop: the first layout, then the strips' own
        qt.processEvents()
    assert desktopstrips.stale_strips(window) == []
    bars = [b for b in window.findChildren(QTabBar, options=Qt.FindChildOption.FindDirectChildrenOnly) if b.isVisible()]
    shown = [{b.tabText(k) for k in range(b.count())} for b in bars]
    assert {"Material gallery", "Object groups", "Buildings"} in shown
    assert {"Material gallery", "Object groups"} not in shown
    assert not any(b.usesScrollButtons() for b in bars)  # a narrow dock elides its tabs, none sits scrolled out
    for b in bars:
        assert all(b.rect().contains(b.tabRect(k)) for k in range(b.count()))
    window.close()
