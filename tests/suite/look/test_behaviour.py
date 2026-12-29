"""``suite.look.behaviour``: the style-hint table both looks' styles answer the same, the access keys and the surface tag."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QStyle,
    QStyleFactory,
    QWidget,
)

from annotoolbox.suite.look import behaviour, theme, winui

HINT = QStyle.StyleHint
ASKED = (*behaviour.HINTS, HINT.SH_UnderlineShortcut)


def _styles():
    """The Toolbox look's style and the WinUI 3 look's: its own base where Qt has it, else the nearest Qt style."""
    base = winui.BASE_STYLE if winui.BASE_STYLE.lower() in {key.lower() for key in QStyleFactory.keys()} else "Windows"
    return behaviour.CBehaviourStyle("Fusion"), behaviour.CBehaviourStyle(base)


@pytest.fixture
def keys(qt):
    state = behaviour.access_keys()
    state.install()
    state.show(False)
    yield state
    state.show(False)


def test_both_looks_styles_answer_every_hint_of_the_table_the_same(keys):
    toolbox, other = _styles()
    assert [toolbox.styleHint(hint) for hint in ASKED] == [other.styleHint(hint) for hint in ASKED]
    page, absolute = (
        toolbox.styleHint(HINT.SH_Slider_PageSetButtons),
        toolbox.styleHint(HINT.SH_Slider_AbsoluteSetButtons),
    )
    assert (
        page == Qt.MouseButton.LeftButton.value and absolute == Qt.MouseButton.MiddleButton.value
    )  # a track click pages
    selectable = toolbox.styleHint(HINT.SH_MessageBox_TextInteractionFlags)
    assert selectable & Qt.TextInteractionFlag.TextSelectableByMouse.value  # an error text can be copied


def test_the_winui_style_is_a_behaviour_style_so_it_answers_the_table_too():
    assert issubclass(winui.CWinUiStyle, behaviour.CBehaviourStyle)
    assert behaviour.answer(HINT.SH_ToolTip_WakeUpDelay) is None  # what the table leaves out is the base style's


def test_a_hint_the_table_leaves_out_is_the_base_styles(keys):
    toolbox, _other = _styles()
    plain = QStyleFactory.create("Fusion")
    assert toolbox.styleHint(HINT.SH_ToolTip_WakeUpDelay) == plain.styleHint(HINT.SH_ToolTip_WakeUpDelay)


def _press(widget: QWidget, key: Qt.Key) -> None:
    QApplication.sendEvent(widget, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))


def test_the_access_keys_show_after_alt_and_go_with_a_click_escape_or_another_window(keys):
    toolbox, other = _styles()
    window = QWidget()
    window.show()
    assert not toolbox.styleHint(HINT.SH_UnderlineShortcut) and not other.styleHint(HINT.SH_UnderlineShortcut)
    _press(window, Qt.Key.Key_Alt)
    assert toolbox.styleHint(HINT.SH_UnderlineShortcut) == other.styleHint(HINT.SH_UnderlineShortcut) == 1
    _press(window, Qt.Key.Key_Escape)
    assert not toolbox.styleHint(HINT.SH_UnderlineShortcut)
    _press(window, Qt.Key.Key_Alt)
    place = QPointF(1, 1)
    click = QMouseEvent(
        QEvent.Type.MouseButtonPress, place, place, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )  # fmt: skip
    QApplication.sendEvent(window, click)
    assert not other.styleHint(HINT.SH_UnderlineShortcut)
    _press(window, Qt.Key.Key_Alt)
    QApplication.sendEvent(window, QEvent(QEvent.Type.WindowDeactivate))
    assert not other.styleHint(HINT.SH_UnderlineShortcut)
    window.close()


def test_the_surface_of_a_widget_is_its_tag_else_its_place(qt):
    window = QMainWindow()
    central, dock, stack = QLabel("page"), QDockWidget("dock", window), QStackedWidget()
    window.setCentralWidget(central)
    assert behaviour.surface_of(central) == behaviour.CONTENT and behaviour.surface_of(dock) == behaviour.CONTENT
    assert behaviour.surface_of(window) == behaviour.BASE and behaviour.surface_of(QLabel()) == behaviour.BASE
    window.setCentralWidget(stack)  # a stack of pages is not content itself; its pages are
    page = QLabel("a page")
    stack.addWidget(page)
    assert behaviour.surface_of(stack) == behaviour.BASE and behaviour.surface_of(page) == behaviour.CONTENT
    behaviour.mark(page, behaviour.BASE)  # the layout says otherwise: the tag wins over the place
    assert behaviour.surface_of(page) == behaviour.BASE
    behaviour.mark(page, "nonsense")  # a tag that names no layer is no tag
    assert behaviour.surface_of(page) == behaviour.CONTENT


def test_tagging_writes_the_place_down_once_and_keeps_a_tag_that_was_set(qt):
    window = QMainWindow()
    tagged, dock = QLabel("a"), QDockWidget("dock", window)
    window.setCentralWidget(tagged)
    behaviour.mark(tagged, behaviour.BASE)
    behaviour.tag_surfaces(window)
    assert (
        tagged.property(behaviour.SURFACE) == behaviour.BASE and dock.property(behaviour.SURFACE) == behaviour.CONTENT
    )


def test_theme_makes_the_toolbox_style_a_behaviour_style_over_fusion(qt):
    theme.use_look(theme.TOOLBOX, has_backdrop=False)
    style = QApplication.style()
    assert isinstance(style, behaviour.CBehaviourStyle) and style.baseStyle().name().lower() == "fusion"
    assert theme.use_look(theme.TOOLBOX, has_backdrop=False) == theme.TOOLBOX
    assert QApplication.style() is style  # the same look again keeps the style
