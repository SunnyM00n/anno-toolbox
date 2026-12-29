"""The translation window's link to the running Toolbox: "Show in the Toolbox" finds the widget or menu entry that shows
a string id, brings its app and window to the front, opens its menu and flashes an outline; "Select" does the reverse,
a Ctrl+click on any text selects the id in the editor.

``Finder(index)`` does both searches over the live widgets (``find(ident)`` returns ``Target``s, ``ids_at(widget, pos)``
the ids a click landed on); ``show(target, shell)`` jumps there; ``Picker`` is the app-wide Ctrl+click filter. Which
texts are matched, and what cannot be reached, is in docs/tool-suite.md section 25.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QComboBox,
    QGroupBox,
    QLabel,
    QMenu,
    QMenuBar,
    QTabBar,
    QToolBar,
    QToolButton,
    QWidget,
)

from .locate import Index

FLASH_MS = 2500
PICK_PARENTS = 2  # a click on a label's frame or a button's icon may land on the widget around the text


@dataclass
class Target:
    """What shows an id: a widget, or an action (a menu entry, a tool bar button) with the widgets that carry it."""

    widget: QWidget | None = None
    action: QAction | None = None
    tab: tuple[QTabBar, int] | None = None


def widget_texts(widget: QObject) -> list[str]:
    """The texts a widget or action shows to a person (a text field's content is theirs, not ours, and is left out)."""
    out: list[str] = []
    if isinstance(widget, QAction):
        out += [widget.text(), widget.toolTip(), widget.statusTip()]
        return [text for text in out if text]
    if isinstance(widget, QWidget):
        out += [widget.toolTip(), widget.windowTitle(), widget.statusTip()]
        if isinstance(widget, (QAbstractButton, QLabel)):
            out.append(widget.text())
        elif isinstance(widget, (QGroupBox, QMenu)):
            out.append(widget.title())
        elif isinstance(widget, QComboBox):
            out += [widget.itemText(i) for i in range(widget.count())]
        elif isinstance(widget, QTabBar):
            out += [widget.tabText(i) for i in range(widget.count())]
        placeholder = getattr(widget, "placeholderText", None)
        if callable(placeholder):
            out.append(placeholder())
    return [text for text in out if text]


class Finder:
    def __init__(self, index: Index, own: QWidget | None = None) -> None:
        self.index, self.own = index, own  # ``own``: the translation window, whose texts are not looked at

    def _skip(self, widget: QWidget) -> bool:
        return self.own is not None and widget.window() is self.own.window()

    def find(self, ident: str) -> list[Target]:
        """The live widgets and actions that show the id's text, the visible ones first."""
        found: list[Target] = []
        seen: set[int] = set()
        for widget in QApplication.allWidgets():
            if self._skip(widget):
                continue
            if isinstance(widget, QTabBar):
                found += [
                    Target(tab=(widget, i)) for i in range(widget.count()) if self.index.shows(ident, widget.tabText(i))
                ]
            elif any(self.index.shows(ident, text) for text in widget_texts(widget)):
                found.append(Target(widget=widget))
            for action in QWidget.actions(widget):  # not ``widget.actions()``: an app's widget may name a field so
                if id(action) not in seen and any(self.index.shows(ident, text) for text in widget_texts(action)):
                    seen.add(id(action))
                    found.append(Target(action=action, widget=widget))
        found.sort(key=lambda target: not self.visible(target))
        return found

    @staticmethod
    def visible(target: Target) -> bool:
        if target.tab is not None:
            return target.tab[0].isVisible()
        return bool(target.widget is not None and (target.widget.isVisible() or isinstance(target.widget, QMenu)))

    def ids_at(self, widget: QWidget, position: QPoint | None = None) -> list[str]:
        """The ids of the text under a click: the entry of a menu or tab bar at the position, else the widget's own
        texts, then those of the widgets around it."""
        candidates: list[str] = []
        if position is not None:
            local = widget.mapFromGlobal(position)
            if isinstance(widget, (QMenu, QMenuBar, QToolBar)) and (action := widget.actionAt(local)) is not None:
                candidates += widget_texts(action)
            if isinstance(widget, QTabBar) and (tab := widget.tabAt(local)) >= 0:
                candidates.append(widget.tabText(tab))
        if isinstance(widget, QToolButton) and widget.defaultAction() is not None:
            candidates += widget_texts(widget.defaultAction())
        node: QWidget | None = widget
        for _ in range(PICK_PARENTS + 1):
            if node is None:
                break
            candidates += widget_texts(node)
            node = node.parentWidget()
        for text in candidates:
            if ids := self.index.ids_for(text):
                return ids
        return []


class _Outline(QWidget):
    """A frame drawn over a widget for a moment, on its own window (the widget's look is not touched)."""

    def __init__(self, around: QWidget, rect: QRect | None = None) -> None:
        window = around.window()
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        box = rect or QRect(0, 0, around.width(), around.height())
        top_left = around.mapTo(window, box.topLeft())
        self.setGeometry(QRect(top_left, box.size()).adjusted(-3, -3, 3, 3))
        self.show()
        self.raise_()
        QTimer.singleShot(FLASH_MS, self.deleteLater)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setPen(QPen(QColor("#f28c28"), 3))
        painter.drawRect(self.rect().adjusted(1, 1, -2, -2))


def _page_key(widget: QWidget, shell) -> str | None:
    pages = getattr(shell, "m_pages", {})
    node: QWidget | None = widget
    while node is not None:
        for key, page in pages.items():
            if page is node:
                return key
        node = node.parentWidget()
    return None


def _menu_chain(action: QAction) -> list[tuple[QWidget, QAction]]:
    """The (menu bar or menu, entry) steps from the top down to an action in a menu: the entry that opens each menu."""
    for menu in QApplication.allWidgets():
        if isinstance(menu, QMenu) and action in menu.actions():
            opener = next(
                (
                    (holder, menu_action)
                    for holder in QApplication.allWidgets()
                    if isinstance(holder, (QMenu, QMenuBar))
                    for menu_action in holder.actions()
                    if menu_action.menu() is menu
                ),
                None,
            )
            return ([opener] if opener else []) + [(menu, action)]
    return []


def show(target: Target, shell=None) -> str:
    """Jump to a target: its app to the front, its window raised, its menu opened and the entry marked, or an outline
    around the widget. Returns "" or what could not be done."""
    widget = target.tab[0] if target.tab else target.widget
    if widget is None:
        return "gone"
    key = _page_key(widget, shell) if shell is not None else None
    if key is not None:
        shell.show_app(key)
    window = widget.window()
    window.show()
    window.raise_()
    window.activateWindow()
    if target.tab is not None:
        bar, index = target.tab
        bar.setCurrentIndex(index)
        _Outline(bar, bar.tabRect(index))
        return ""
    if target.action is not None and isinstance(widget, (QMenu, QMenuBar)):
        return _open_menu(target.action, widget)
    if target.action is not None and isinstance(widget, QToolBar):
        button = widget.widgetForAction(target.action)
        if button is not None:
            _Outline(button)
            return ""
        return "hidden"
    if not widget.isVisible():
        return "hidden"
    if widget.focusPolicy() != Qt.FocusPolicy.NoFocus:
        widget.setFocus()
    _Outline(widget)
    return ""


def _open_menu(action: QAction, menu: QWidget) -> str:
    """Open the menus down to the entry and mark it (the person closes them with Esc)."""
    chain = _menu_chain(action)
    if not chain:
        return "hidden"
    for holder, entry in chain:
        holder.setActiveAction(entry)
    return ""


class Picker(QObject):
    """An application-wide Ctrl+click filter: the click on a text of the Toolbox calls ``picked(ids)`` instead of acting."""

    def __init__(self, finder: Finder, picked: Callable[[list[str]], None], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.finder, self.picked = finder, picked

    def install(self) -> None:
        QApplication.instance().installEventFilter(self)

    def remove(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)

    def eventFilter(self, obj, event) -> bool:
        if (
            event.type() == QEvent.Type.MouseButtonPress
            and isinstance(event, QMouseEvent)
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
            and event.button() == Qt.MouseButton.LeftButton
        ):
            position = event.globalPosition().toPoint()
            widget = QApplication.widgetAt(position)
            if widget is not None and not self.finder._skip(widget):
                ids = self.finder.ids_at(widget, position)
                if ids:
                    self.picked(ids)
                    return True
        return False
