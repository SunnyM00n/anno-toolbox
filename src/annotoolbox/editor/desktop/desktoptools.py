"""The island editor's tool palette and tool-options bar. ``toolitems`` says what is where and when it is enabled (plain
data, no Qt); ``make_actions`` makes the actions the buttons and the menus share, ``CPalette`` is the column of tools at
the view's edge and ``COptions`` the bar of the active tool's variants and settings. Plan:
``docs/apps/island-editor.md`` ("Layout").
"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QEvent, QRect, QSize, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QPainter, QPalette
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QSpinBox,
    QStackedWidget,
    QToolBar,
    QToolButton,
    QWidget,
)

from ...infra.i18n import tr
from ...suite.widgets.icons import icon
from ..modes import TOOL_LETTERS, available
from ..toolitems import OPTIONS, PALETTE, SItem

PALETTE_ICON_PX, OPTION_ICON_PX = 24, 16


def one_line(label: str) -> str:
    """A two-line button label on one line (a hyphen that ended the first line joins the words)."""
    return label.replace("-\n", "").replace("\n", " ")


def tool_tip(item: SItem) -> str:
    """What a command's tool tip says: its tip, else its label; a palette button also names the tool's key."""
    text = tr(item.tip) if item.tip else one_line(tr(item.label))
    if item.home == PALETTE and f"({TOOL_LETTERS[item.at[0]]})" not in text:
        text = f"{one_line(tr(item.label))} ({TOOL_LETTERS[item.at[0]]})\n{text}"
    return text


def make_actions(parent: QWidget, items: Iterable[SItem]) -> dict[str, QAction]:
    """One action per button or toggle of ``items``. The palette's buttons are one exclusive group; the tool variants
    (``tool_*``) are another that may have none on (Select has no variant), and so are the gizmo buttons."""
    out: dict[str, QAction] = {}
    groups = {
        "pick_": QActionGroup(parent),
        "tool_": QActionGroup(parent),
        "gizmo_": QActionGroup(parent),
    }
    groups["tool_"].setExclusionPolicy(QActionGroup.ExclusionPolicy.ExclusiveOptional)
    for item in items:
        if item.kind not in ("button", "toggle") or item.id in out:
            continue
        action = QAction(icon(item.icon), one_line(tr(item.label)), parent)  # a label of the old buttons had two lines
        action.setToolTip(tool_tip(item))
        action.setCheckable(item.kind == "toggle")
        out[item.id] = action
        for prefix, group in groups.items():
            if item.id.startswith(prefix):
                group.addAction(action)
    return out


def _cluster(item: SItem) -> str:
    """The group of a tool option: the gizmo's buttons, the tool's variants (and their choices), the number fields,
    the other actions; a separator stands between two groups."""
    if item.kind == "spin":
        return "field"
    if item.id.startswith("gizmo_"):
        return "gizmo"
    return "variant" if item.id.startswith("tool_") or item.kind == "combo" else "action"


class CCheckMark(QWidget):
    """A bar along the edge of a checked toggle button (the left edge of a button in a column, else the bottom), so the
    state is not told by colour alone (WCAG 1.4.1) in either look; it draws in the text colour, over the button."""

    BAR_PX = 3

    def __init__(self, button: QToolButton, orientation: Qt.Orientation) -> None:
        super().__init__(button)
        self.m_orientation = orientation
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        button.installEventFilter(self)
        button.toggled.connect(lambda _checked: self.update())
        self.setGeometry(button.rect())
        self.show()

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.Resize:
            self.setGeometry(watched.rect())
        return False

    def paintEvent(self, _event) -> None:
        button = self.parentWidget()
        if not isinstance(button, QToolButton) or not button.isChecked():
            return
        wide, high = self.width(), self.height()
        bar = (
            QRect(0, 0, self.BAR_PX, high)
            if self.m_orientation == Qt.Orientation.Vertical
            else QRect(0, high - self.BAR_PX, wide, self.BAR_PX)
        )
        QPainter(self).fillRect(bar, self.palette().color(QPalette.ColorRole.WindowText))


class CPalette(QToolBar):
    """The tools in a column at the view's edge, one button each, in the order of ``items``; the tool tip has the
    key."""

    def __init__(self, actions: dict[str, QAction], items: Iterable[SItem], parent=None) -> None:
        super().__init__(tr("islands.tool_palette"), parent)
        self.setObjectName("islandsPalette")
        self.setOrientation(Qt.Orientation.Vertical)
        self.setMovable(False)
        self.setFloatable(False)
        self.setIconSize(QSize(PALETTE_ICON_PX, PALETTE_ICON_PX))
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.setAccessibleName(tr("islands.tool_palette"))
        self.m_ids = [item.id for item in items if item.home == PALETTE and item.id in actions]
        for id in self.m_ids:
            self.addAction(actions[id])
        for button in self.findChildren(QToolButton):
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            CCheckMark(button, Qt.Orientation.Vertical)


class COptions(QWidget):
    """The bar of the active tool's settings: its variants as buttons, then its number fields and choices.
    ``fieldChanged(id, value)`` for a field; ``show_tool`` turns to a tool's row."""

    fieldChanged = Signal(str, object)

    def __init__(self, actions: dict[str, QAction], items: Iterable[SItem], tools: Iterable[str], parent=None) -> None:
        super().__init__(parent)
        self.m_actions = actions
        self.m_fields: dict[str, list[QWidget]] = {}
        self._m_needs: list[tuple[QWidget, str]] = []
        self.m_pages = QStackedWidget()
        self.m_tools: dict[str, int] = {}  # tool -> the page of its row
        shown = [item for item in items if item.home == OPTIONS]
        blank = QWidget()
        rows = [blank]
        self.m_pages.addWidget(blank)  # no island, or a tool without options
        for tool in tools:
            own = [item for item in shown if tool in item.at]
            if own:
                row = self._row(tool, own)
                rows.append(row)
                self.m_tools[tool] = self.m_pages.addWidget(row)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.m_pages)
        self.m_pages.setFixedHeight(max(page.sizeHint().height() for page in rows))
        self.setAccessibleName(tr("islands.tool_options"))

    def show_tool(self, tool: str | None) -> None:
        """Turn to ``tool``'s row (an empty one for None and for a tool without options)."""
        self.m_pages.setCurrentIndex(self.m_tools.get(tool or "", 0))

    def apply_state(self, state: dict) -> None:
        """Enable each field that needs something according to the editor's ``state`` (the buttons are actions)."""
        for widget, requirement in self._m_needs:
            widget.setEnabled(available(requirement, state))

    def set_field(self, id: str, value) -> None:
        """Set every widget of that field (a brush's radius sits in several rows) without sending a change."""
        for widget in self.m_fields.get(id, ()):
            widget.blockSignals(True)
            if isinstance(widget, QComboBox):
                widget.setCurrentIndex(int(value))
            elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
                widget.setValue(value)
            widget.blockSignals(False)

    # building
    def _row(self, tool: str, own: list[SItem]) -> QToolBar:
        """One tool's row: a toolbar, so what does not fit goes behind its »."""
        row = QToolBar(self)
        row.setObjectName(f"islandsOptions_{tool}")  # inside the options bar, not a window's tool bar: no saved state
        row.setMovable(False)
        row.setFloatable(False)
        row.setIconSize(QSize(OPTION_ICON_PX, OPTION_ICON_PX))
        row.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        title = QLabel(self._name_of(tool))
        title.setObjectName("toolName")
        title.setContentsMargins(6, 0, 10, 0)
        row.addWidget(title)
        last = ""
        for item in own:
            cluster = _cluster(item)
            if last and cluster != last:
                row.addSeparator()
            last = cluster
            if item.kind in ("spin", "combo"):
                row.addWidget(self._field(item))
            else:
                row.addAction(self.m_actions[item.id])
        for button in row.findChildren(QToolButton):
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            CCheckMark(button, Qt.Orientation.Horizontal)
        return row

    def _name_of(self, tool: str) -> str:
        action = self.m_actions.get(f"pick_{tool}")
        return one_line(action.text()).replace("&", "") if action is not None else tool

    def _field(self, item: SItem) -> QWidget:
        box = QWidget()
        layout = QHBoxLayout(box)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(4)
        layout.addWidget(QLabel(tr(item.label)))
        if item.kind == "spin":
            widget = QDoubleSpinBox(decimals=item.decimals) if item.decimals else QSpinBox()
            widget.setRange(item.min_value, item.max_value)  # type: ignore[arg-type]
            widget.setSingleStep(item.step)  # type: ignore[arg-type]
            widget.setValue(item.value)  # type: ignore[arg-type]
            widget.setKeyboardTracking(False)
            widget.setFixedWidth(72)
            widget.valueChanged.connect(lambda value, id=item.id: self.fieldChanged.emit(id, value))
        else:
            widget = QComboBox()
            widget.addItems([tr(choice) for choice in item.choices])
            widget.currentIndexChanged.connect(lambda k, id=item.id: self.fieldChanged.emit(id, k))
        widget.setToolTip(tr(item.tip) if item.tip else "")
        widget.setAccessibleName(one_line(tr(item.label)))
        layout.addWidget(widget)
        self.m_fields.setdefault(item.id, []).append(widget)
        self._m_needs.append((box, item.requirement))
        return box
