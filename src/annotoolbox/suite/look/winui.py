"""The WinUI 3 look in Qt Widgets (docs/ux-design.md, section G): Qt's ``windows11`` style, which draws most controls
from WinUI's values already, and what it lacks. ``theme`` is the entry; this module is the look's own part.

``CWinUiStyle`` is the style: it adds WinUI's measures (20 px check marks, the compact height of fields and rows), puts a
window's content on the opaque layer as each widget is polished and asks for a pop-up's Acrylic. ``font`` is the
look's type, ``stylesheet`` the sheet for what the base style leaves to the older Windows theme (dock titles,
splitters, tool bars, the status bar). ``layer(window)`` and ``unlayer(window)`` set and take back the layer.
"""

from __future__ import annotations

from string import Template

from PySide6.QtGui import QColor, QFont, QGuiApplication, QPalette
from PySide6.QtWidgets import QListView, QMenu, QStyle, QTreeView, QWidget

from . import behaviour, glass, winuivalues

BASE_STYLE = "windows11"  # Qt's style the look stands on; it exists on Windows 11 only
LAYER = "winuiLayer"  # the dynamic property of a widget that was given the content layer's background
BODY, CAPTION = "BodyTextBlockFontSize", "CaptionTextBlockFontSize"
SEMIBOLD = 600  # WinUI's emphasis; it has no bold
FLYOUTS = ("QComboBoxPrivateContainer", "QTipLabel")  # Qt's own pop-ups beside a menu, by class name
INDICATORS = (
    QStyle.PixelMetric.PM_IndicatorWidth,
    QStyle.PixelMetric.PM_IndicatorHeight,
    QStyle.PixelMetric.PM_ExclusiveIndicatorWidth,
    QStyle.PixelMetric.PM_ExclusiveIndicatorHeight,
)
# The fields whose height WinUI's compact density names, by the table's key.
FIELD_HEIGHTS = {
    QStyle.ContentsType.CT_LineEdit: "TextControlThemeMinHeight",
    QStyle.ContentsType.CT_SpinBox: "TextControlThemeMinHeight",
    QStyle.ContentsType.CT_ComboBox: "ComboBoxMinHeight",
}
FIELD_MARGIN_PX = 4  # the least a field keeps round its line of text [our choice]

# Only what the base style does not draw the WinUI way: a rule that gives a control a border or a background would
# replace the style's whole drawing of it.
STYLE = Template("""
QMainWindow[glass="on"] { background: transparent; }
QMainWindow[glass="refused"] { background: $bg; }
QDialog { background: $panel; }
QMainWindow::separator { background: $panel; width: 4px; height: 4px; }
QMainWindow::separator:hover { background: $hover_panel; }
QSplitter::handle { background: $panel; }
QSplitter::handle:horizontal { width: 4px; }
QSplitter::handle:vertical { height: 4px; }
QSplitter::handle:hover { background: $hover_panel; }
QToolBar { background: transparent; border: 0; spacing: 2px; }
QToolBar::separator { background: $divider_base; width: 1px; height: 1px; margin: 4px; }
QDockWidget { font-weight: $semibold; }
QDockWidget::title { background: $panel; padding: 6px 12px; border-bottom: 1px solid $divider; text-align: left; }
QDockWidget::close-button, QDockWidget::float-button { background: transparent; border: 0; border-radius: ${radius}px; }
QDockWidget::close-button:hover, QDockWidget::float-button:hover { background: $hover_panel; }
QDockWidget::close-button:pressed, QDockWidget::float-button:pressed { background: $pressed_panel; }
QTabWidget::pane { background: $panel; border: 0; }
QStatusBar { background: transparent; }
QLabel#groupLabel { color: $dim; font-weight: $semibold; }
QLabel#note { color: $dim; font-size: ${caption}pt; }
""")
# What every scheme and a contrast theme keep: no colour of the look's own.
PLAIN_STYLE = Template("""
QStatusBar::item { border: 0; }
QLabel#hud { background: rgba(0, 0, 0, 170); color: #ececec; padding: 1px 6px; border-radius: 2px; }
QLabel#modeLabel { padding: 0 10px; font-weight: $semibold; }
QStatusBar[mode] { color: $mode_text; }
QStatusBar[mode] QLabel { color: $mode_text; }
""")

_g_panel = ""  # the content layer's colour of the scheme in use ("" while the look is not applied)
_g_is_dark = True
_g_scale = 1.0  # the interface size, 1.0 for 100 %


def use(panel: str, is_dark: bool) -> None:
    """What the style needs of the theme in use: the layer's colour ("" for none: another look, a contrast theme)
    and the scheme."""
    global _g_panel, _g_is_dark
    _g_panel, _g_is_dark = panel, is_dark


def set_scale(scale: float) -> None:
    """The interface size the style's measures follow, 1.0 for 100 %."""
    global _g_scale
    _g_scale = scale


def is_high_contrast() -> bool:
    """Whether Windows shows a contrast theme: the look then adds no colour of its own."""
    hints = QGuiApplication.styleHints()
    try:
        from PySide6.QtCore import Qt

        return hints is not None and hints.accessibility().contrastPreference() == Qt.ContrastPreference.HighContrast
    except AttributeError:  # a Qt without the accessibility hints
        return False


def font(system: QFont, families, percent: int) -> QFont:
    """The look's font from the system's: WinUI's family where the system has one (``families``: its font database),
    WinUI's body size, ``percent`` of it."""
    made = QFont(system)
    family = winuivalues.font_family(families)
    if family:
        made.setFamilies([family])
    made.setPointSizeF(winuivalues.points(BODY) * percent / 100.0)
    return made


def caption(body: QFont) -> QFont:
    """The Caption font beside a body font: tool tips and notes."""
    made = QFont(body)
    made.setPointSizeF(body.pointSizeF() * winuivalues.points(CAPTION) / winuivalues.points(BODY))
    return made


def stylesheet(colors: dict[str, str], mode_text: str, percent: int = 100, is_plain: bool = False) -> str:
    """The look's sheet in ``colors`` (the theme's and ``winuivalues.surfaces``'); ``is_plain``: a contrast theme."""
    plain = PLAIN_STYLE.substitute(mode_text=mode_text, semibold=SEMIBOLD)
    if is_plain:
        return plain
    return (
        STYLE.substitute(
            colors,
            semibold=SEMIBOLD,
            radius=winuivalues.pixels("ControlCornerRadius"),
            caption=round(winuivalues.points(CAPTION) * percent / 100.0, 2),
        )
        + plain
    )


def _fill(widget: QWidget) -> None:
    colors = widget.palette()
    colors.setColor(QPalette.ColorRole.Window, QColor(_g_panel))
    widget.setPalette(colors)
    widget.setAutoFillBackground(True)
    widget.setProperty(LAYER, True)


def _clear(widget: QWidget) -> None:
    if widget.property(LAYER):
        widget.setPalette(QPalette())
        widget.setAutoFillBackground(False)
        widget.setProperty(LAYER, None)


def layer(window: QWidget) -> None:
    """Put the content of ``window`` (what ``behaviour.surface_of`` says stands on the content layer) on the opaque
    layer in the colour of the scheme in use (again after a change of scheme); a widget made later gets it when the
    style polishes it."""
    for widget in behaviour.candidates(window):
        if _g_panel and behaviour.surface_of(widget) == behaviour.CONTENT:
            _fill(widget)
        else:
            _clear(widget)


def unlayer(window: QWidget) -> None:
    """Take the layer's background back from the content of ``window`` (another look follows)."""
    for widget in behaviour.candidates(window):
        _clear(widget)


class CWinUiStyle(behaviour.CBehaviourStyle):
    """Qt's ``windows11`` style with WinUI's measures, layers and pop-up material (module docstring); its behaviour
    is the table of ``behaviour``, the same as the Toolbox look's."""

    def __init__(self) -> None:
        super().__init__(BASE_STYLE)
        self.m_indicator = winuivalues.pixels("CheckBoxSize")
        self.m_heights = {kind: winuivalues.pixels(key, is_compact=True) for kind, key in FIELD_HEIGHTS.items()}
        self.m_tree_row = winuivalues.pixels("TreeViewItemMinHeight", is_compact=True)
        self.m_list_row = winuivalues.pixels("ListViewItemMinHeight", is_compact=True)

    def pixelMetric(self, metric, option=None, widget=None):
        if metric in INDICATORS:
            return round(self.m_indicator * _g_scale)
        return super().pixelMetric(metric, option, widget)

    def sizeFromContents(self, kind, option, size, widget=None):
        found = super().sizeFromContents(kind, option, size, widget)  # pyright: ignore[reportArgumentType]
        height = self.m_heights.get(kind)
        if height is not None and option is not None:
            found.setHeight(max(round(height * _g_scale), option.fontMetrics.height() + FIELD_MARGIN_PX))
        elif kind == QStyle.ContentsType.CT_ItemViewItem:
            # a row is never lower than the density's; a table keeps its own height (WinUI's release has no table)
            least = self.m_tree_row if isinstance(widget, QTreeView) else self.m_list_row
            if isinstance(widget, QTreeView | QListView):
                found.setHeight(max(found.height(), round(least * _g_scale)))
        return found

    def polish(self, target):
        made = super().polish(target)
        if isinstance(target, QWidget):
            if _g_panel and behaviour.surface_of(target) == behaviour.CONTENT:
                _fill(target)
            elif target.isWindow() and (isinstance(target, QMenu) or target.metaObject().className() in FLYOUTS):
                glass.dress_flyout(target, _g_is_dark)
        return made

    def unpolish(self, target):
        if isinstance(target, QWidget):
            _clear(target)
        return super().unpolish(target)
