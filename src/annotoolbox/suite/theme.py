"""The island editor's look: after Anno 1800's internal editor, with an orange accent - a dark palette and a light
one, the window following the system's (live) unless the setting says otherwise - and the status bar's colour per
editing mode. Plan: ``docs/island-editor.md`` ("Layout").

``apply(window, setting)`` is the entry: the palette (the application's and the window's) and the style sheet. Text
stands at 4.5 : 1 or more against its background in both schemes (``tests/suite/test_theme.py`` measures grabs).
"""

from __future__ import annotations

from string import Template

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette

from . import qtlang

SCHEMES = {
    "dark": {
        "bg": "#262626",
        "panel": "#303030",
        "field": "#1e1e1e",
        "raised": "#3b3b3b",
        "edge": "#181818",
        "text": "#d6d6d6",
        "dim": "#8d8d8d",
        "accent": "#f28c28",
        "accent_text": "#f28c28",
        "accent_dim": "#6f4318",
        "checked_text": "#ffffff",
        "danger": "#e0523c",
        "icon": "#d6d6d6",
    },
    "light": {
        "bg": "#e4e4e4",
        "panel": "#efefef",
        "field": "#ffffff",
        "raised": "#d4d4d4",
        "edge": "#b0b0b0",
        "text": "#1f1f1f",
        "dim": "#666666",
        "accent": "#d46a0a",
        "accent_text": "#9c4c00",  # the accent as a text colour: 4.5 : 1 on the light backgrounds, which the accent is not
        "accent_dim": "#f5cfa6",
        "checked_text": "#1f1f1f",
        "danger": "#c23a24",
        "icon": "#3a3a3a",
    },
}
# The status bar's colour says which mode the editor is in (1800: purple in object mode, red-orange in terrain mode).
# Each is dark enough for ``MODE_TEXT`` to stand at 4.5 : 1 on it.
MODE_COLORS = {
    "dark": {"none": "#383838", "view": "#4a4a4a", "object": "#6a2c9e", "terrain": "#b8431a", "path": "#1f6a8a"},
    "light": {"none": "#757575", "view": "#5e5e5e", "object": "#8a4cc0", "terrain": "#bd4f1f", "path": "#2f7797"},
}
MODE_TEXT = {"dark": "#ececec", "light": "#ffffff"}
# The road piece editor's canvas (roadcanvas.PieceCanvas): background, grid by line weight, outlines, picks
# (a translucent one is #AARRGGBB, as Qt reads it).
CANVAS = {
    "dark": {
        "bg": "#1e2328",
        "grid_whole": "#4a535d",
        "grid_half": "#353d45",
        "grid": "#2c333a",
        "edge": "#5affffff",
        "pick": "#4fa3d9",
        "hot": "#ffd166",
        "node": "#e07a5f",
        "outline": "#b4ffc450",
        "outline_fill": "#1effc450",
        "note": "#8a949e",
    },
    "light": {
        "bg": "#eef0f2",
        "grid_whole": "#b4bcc4",
        "grid_half": "#cfd5da",
        "grid": "#e0e4e7",
        "edge": "#5a000000",
        "pick": "#1f78b4",
        "hot": "#c98a00",
        "node": "#c4553a",
        "outline": "#c8d68a14",
        "outline_fill": "#28d68a14",
        "note": "#5f6a74",
    },
}
SETTINGS = ("system", "light", "dark")

_g_scheme = "dark"

STYLE = Template("""
QMainWindow::separator { background: $edge; width: 3px; height: 3px; }
QMenuBar { background: $bg; color: $text; }
QMenuBar::item:selected, QMenu::item:selected { background: $accent_dim; }
QMenu { background: $panel; color: $text; border: 1px solid $edge; }
QMenu::item:disabled { color: $dim; }
QToolBar { border: 0; spacing: 0; padding: 0; }
QDockWidget::title { background: $raised; padding: 3px 6px; color: $text; }
QDockWidget { color: $text; }
QTabBar::tab { background: transparent; color: $dim; padding: 3px 10px; border: 0; border-bottom: 2px solid transparent; }
QTabBar::tab:hover { color: $text; }
QTabBar::tab:selected { color: $accent_text; border-bottom: 2px solid $accent; }
QTabWidget::pane { border: 1px solid $edge; top: -1px; }
QToolButton { color: $text; background: transparent; border: 1px solid transparent; border-radius: 2px; padding: 2px 4px; }
QToolButton:hover { background: $raised; border-color: $edge; }
QToolButton:checked { color: $checked_text; background: $accent_dim; border-color: $accent; }
QToolButton:disabled { color: $dim; }
QPushButton { background: $raised; color: $text; border: 1px solid $edge; border-radius: 2px; padding: 3px 10px; }
QPushButton:hover { border-color: $accent; }
QPushButton:checked { background: $accent_dim; border-color: $accent; }
QPushButton:disabled { color: $dim; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit, QTextEdit, QListWidget, QListView, QTreeWidget, QTreeView,
QTableWidget, QTableView {
    background: $field; color: $text; border: 1px solid $edge; }
QLineEdit, QPlainTextEdit, QTextEdit { placeholder-text-color: $dim; }
QAbstractItemView { alternate-background-color: $panel; }
QTableView { gridline-color: $edge; }
QTableCornerButton::section { background: $raised; border: 0; }
QScrollArea { background: $bg; }
QScrollArea > QWidget > QWidget { background: $bg; color: $text; }
QComboBox QAbstractItemView { background: $panel; color: $text; selection-background-color: $accent_dim; selection-color: $text; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: $accent; }
QListWidget::item:selected, QListView::item:selected, QTreeWidget::item:selected, QTreeView::item:selected,
QTableWidget::item:selected, QTableView::item:selected { background: $accent_dim; color: $text; }
QListWidget#gallery::item:selected { background: transparent; border: 2px solid $accent; }
QHeaderView::section { background: $raised; border: 0; padding: 2px 4px; color: $text; }
QScrollBar:vertical { width: 10px; background: $bg; }
QScrollBar:horizontal { height: 10px; background: $bg; }
QScrollBar::handle { background: $raised; border-radius: 4px; min-height: 24px; min-width: 24px; }
QScrollBar::handle:hover { background: $dim; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
QSlider::groove:horizontal { height: 4px; background: $field; }
QSlider::handle:horizontal { background: $accent; width: 10px; margin: -4px 0; border-radius: 5px; }
QCheckBox::indicator { width: 12px; height: 12px; border: 1px solid $dim; background: $field; }
QCheckBox::indicator:checked { background: $accent; }
QScrollArea#galleryScroll, QScrollArea#galleryScroll > QWidget > QWidget,
QScrollArea#assetForm, QScrollArea#assetForm > QWidget > QWidget { background: $bg; border: 0; }
QToolTip { background: $panel; color: $text; border: 1px solid $accent; }
QLabel { color: $text; }
QLabel#groupLabel { color: $dim; font-size: 8pt; }
QLabel#note { color: $dim; }
QFrame#groupSeparator { background: $edge; }
QLabel#hud { background: rgba(0, 0, 0, 170); color: #ececec; padding: 1px 6px; border-radius: 2px; }
QLabel#modeLabel { padding: 0 10px; font-weight: bold; }
QStatusBar { background: $edge; color: $text; }
QStatusBar::item { border: 0; }
QStatusBar QLabel { color: $text; }
QStatusBar[mode] { color: $mode_text; }
QStatusBar[mode] QLabel { color: $mode_text; }
""")


SIZES = (90, 100, 115, 130, 150)  # the interface sizes Settings offers, in percent of the system's [I]
_g_base_pt: float | None = None  # the application font's size at the start: what a percent is of


def scheme() -> str:
    """The scheme in use, ``dark`` or ``light``."""
    return _g_scheme


def colors() -> dict[str, str]:
    return SCHEMES[_g_scheme]


def canvas() -> dict[str, str]:
    """The road piece editor's canvas colours in the scheme in use."""
    return CANVAS[_g_scheme]


def resolve(setting: str) -> str:
    """The scheme a setting (``system``, ``light`` or ``dark``) means now; the system's is asked of Qt."""
    if setting in ("light", "dark"):
        return setting
    hints = QGuiApplication.styleHints()
    return "light" if hints is not None and hints.colorScheme() == Qt.ColorScheme.Light else "dark"


def stylesheet() -> str:
    """The style sheet, with a status bar rule per mode (``statusBar().setProperty("mode", ...)``)."""
    modes = "".join(
        f'QStatusBar[mode="{k}"] {{ background: {color}; }}\n' for k, color in MODE_COLORS[_g_scheme].items()
    )
    return STYLE.substitute(SCHEMES[_g_scheme], mode_text=MODE_TEXT[_g_scheme]) + modes


def palette() -> QPalette:
    """The palette every widget takes its colours from; the style sheet only adds the accents."""
    by_role = {k: QColor(value) for k, value in colors().items()}
    qt_palette = QPalette()
    for role, color in (
        (QPalette.ColorRole.Window, by_role["bg"]),
        (QPalette.ColorRole.WindowText, by_role["text"]),
        (QPalette.ColorRole.Base, by_role["field"]),
        (QPalette.ColorRole.AlternateBase, by_role["panel"]),
        (QPalette.ColorRole.Text, by_role["text"]),
        (QPalette.ColorRole.Button, by_role["raised"]),
        (QPalette.ColorRole.ButtonText, by_role["text"]),
        (QPalette.ColorRole.Highlight, by_role["accent_dim"]),
        (QPalette.ColorRole.HighlightedText, by_role["text"]),
        (QPalette.ColorRole.ToolTipBase, by_role["panel"]),
        (QPalette.ColorRole.ToolTipText, by_role["text"]),
        (QPalette.ColorRole.PlaceholderText, by_role["dim"]),
        (QPalette.ColorRole.Link, by_role["accent_text"]),
    ):
        qt_palette.setColor(role, color)
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.ButtonText):
        qt_palette.setColor(QPalette.ColorGroup.Disabled, role, by_role["dim"])
    return qt_palette


def apply_size(percent: int) -> float | None:
    """Set the application's text size to ``percent`` of the size it started with (the system's); every widget
    that sets no font of its own follows. The point size now in use; None without an application. A value that
    is no size offered (``SIZES``) counts as 100."""
    global _g_base_pt
    app = QGuiApplication.instance()
    if not isinstance(app, QGuiApplication):
        return None
    font = QGuiApplication.font()
    if _g_base_pt is None:
        _g_base_pt = font.pointSizeF()
    if _g_base_pt <= 0:  # a font sized in pixels: left as the system gives it
        return None
    font.setPointSizeF(_g_base_pt * (percent if percent in SIZES else 100) / 100.0)
    QGuiApplication.setFont(font)
    return font.pointSizeF()


def apply(widget, setting: str = "system") -> str:
    """Give a top-level window (and everything it parents) the theme the setting means; returns its scheme. The
    application takes the palette too: a widget made later, a dialog or a popup then starts from the theme's
    colours instead of the system's."""
    global _g_scheme
    _g_scheme = resolve(setting)
    qtlang.install()  # Qt's own texts follow the interface language
    # The old sheet goes first, from a polished window: a styled window puts back the palette it had under its
    # first sheet when a sheet is applied again, and one not shown yet keeps its old sheet's rules for its children.
    # A live switch would otherwise leave colours of the scheme before.
    widget.ensurePolished()
    widget.setStyleSheet("")
    colors = palette()
    if QGuiApplication.instance() is not None:
        QGuiApplication.setPalette(colors)
    widget.setPalette(colors)
    widget.setStyleSheet(stylesheet())
    return _g_scheme
