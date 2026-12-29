"""What both looks do the same: the style-hint table and the content surface tag (docs/ux-design.md, "The two looks").

The Toolbox look and the WinUI 3 look differ only in how they draw; how a control answers the person is one
behaviour. ``HINTS`` is the table of the style hints that decide it, ``CBehaviourStyle`` a Qt style over a base style
that answers them from the table (``winui.CWinUiStyle`` is one over Qt's Windows 11 style, ``theme`` makes one over
Fusion for the Toolbox look). ``surface_of(widget)`` says which layer a widget stands on: its ``surface`` property
when the layout set one, else what its place in the window says (``tag_surfaces`` writes that down for both looks).
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QMainWindow,
    QProxyStyle,
    QStackedWidget,
    QStyle,
    QWidget,
)

SURFACE = "surface"  # the dynamic property of a widget: which layer it stands on
CONTENT, BASE = "content", "base"
HINT = QStyle.StyleHint
# One answer for both looks (values our choice where the base styles differ: Fusion, Windows 11).
HINTS: dict[QStyle.StyleHint, int] = {
    # an error text can be selected and copied, and a link in it followed
    HINT.SH_MessageBox_TextInteractionFlags: (
        Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.LinksAccessibleByMouse
    ).value,
    # a click in a slider's track steps a page; only the middle button jumps to the place
    HINT.SH_Slider_AbsoluteSetButtons: Qt.MouseButton.MiddleButton.value,
    HINT.SH_Slider_PageSetButtons: Qt.MouseButton.LeftButton.value,
    HINT.SH_ScrollBar_MiddleClickAbsolutePosition: 0,
    # Windows' menu timing: a sub-menu opens after 400 ms and a sloppy move towards it is forgiven for as long
    HINT.SH_Menu_SubMenuPopupDelay: 400,
    HINT.SH_Menu_SubMenuSloppyCloseTimeout: 400,
    HINT.SH_ComboBox_ListMouseTracking: 1,
    HINT.SH_Menu_SupportsSections: 0,
}


class CAccessKeys(QObject):
    """Whether the access keys (``&File``) show their underlines: after the Alt key, until a click, Escape or another
    window takes over. A style asks ``is_shown`` for ``SH_UnderlineShortcut``; a change repaints the windows."""

    def __init__(self) -> None:
        super().__init__()
        self.is_shown = False
        self.is_installed = False

    def install(self) -> None:
        app = QApplication.instance()
        if app is not None and not self.is_installed:
            app.installEventFilter(self)
            self.is_installed = True

    def show(self, is_shown: bool) -> None:
        if is_shown != self.is_shown:
            self.is_shown = is_shown
            for widget in QApplication.allWidgets():
                if widget.isVisible():
                    widget.update()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.KeyPress:
            key = event.key()  # pyright: ignore[reportAttributeAccessIssue]
            if key == Qt.Key.Key_Alt:
                self.show(True)
            elif key == Qt.Key.Key_Escape:
                self.show(False)
        elif kind in (QEvent.Type.MouseButtonPress, QEvent.Type.WindowDeactivate):
            self.show(False)
        return False


_g_keys = CAccessKeys()


def access_keys() -> CAccessKeys:
    """The one record of the access keys' state (the tests set it)."""
    return _g_keys


def answer(hint: QStyle.StyleHint) -> int | None:
    """The behaviour's answer to the style hint ``hint``; None where the base style answers."""
    if hint == HINT.SH_UnderlineShortcut:
        return int(_g_keys.is_shown)
    return HINTS.get(hint)


class CBehaviourStyle(QProxyStyle):
    """A style over ``base`` (a Qt style name) that answers the hints of ``HINTS`` the one way for every look."""

    def __init__(self, base: str) -> None:
        super().__init__(base)
        _g_keys.install()

    def styleHint(self, hint, option=None, widget=None, returnData=None):
        found = answer(hint)
        return found if found is not None else super().styleHint(hint, option, widget, returnData)


def _structural(widget: QWidget) -> bool:
    """Whether the place of ``widget`` in its window makes it content: a dock, a window's central widget, a page of a
    central stack. A stack of pages and a page that is a window itself are not (their bars stand on the base layer,
    and their own content is found the same way)."""
    if isinstance(widget, QDockWidget):
        return True
    parent = widget.parentWidget()
    if isinstance(parent, QMainWindow) and parent.centralWidget() is widget:
        return not isinstance(widget, QStackedWidget)
    if isinstance(parent, QStackedWidget) and not isinstance(widget, QMainWindow):
        holder = parent.parentWidget()
        return isinstance(holder, QMainWindow) and holder.centralWidget() is parent
    return False


def mark(widget: QWidget, surface: str) -> None:
    """Say which layer ``widget`` stands on (``CONTENT`` or ``BASE``): the layout kit's tag, which both looks follow."""
    widget.setProperty(SURFACE, surface)


def surface_of(widget: QWidget) -> str:
    """The layer ``widget`` stands on: its tag, else the one its place gives."""
    tag = widget.property(SURFACE)
    return tag if tag in (CONTENT, BASE) else (CONTENT if _structural(widget) else BASE)


def candidates(window: QWidget) -> list[QWidget]:
    """The widgets of ``window`` that can stand on the content layer."""
    found: list[QWidget] = list(window.findChildren(QDockWidget))
    holders = [*window.findChildren(QMainWindow), *([window] if isinstance(window, QMainWindow) else [])]
    for holder in holders:
        central = holder.centralWidget()
        if central is not None:
            found.append(central)
            if isinstance(central, QStackedWidget):
                pages = (central.widget(at) for at in range(central.count()))
                found += [page for page in pages if page is not None]
    return found


def tag_surfaces(window: QWidget) -> None:
    """Write the layer down on every candidate of ``window`` that has no tag, so both looks read the same one."""
    for widget in candidates(window):
        if widget.property(SURFACE) not in (CONTENT, BASE):
            mark(widget, surface_of(widget))
