"""The Toolbox's two looks. ``TOOLBOX``: an orange accent, a dark palette and a light one, the window following the
system's (live) unless the setting says otherwise. ``WINUI3``: WinUI 3 on Qt's Windows 11 style (``winui``) with
WinUI's colours, type and measures, the system's accent, opaque content layers and a backdrop where the system has
one (``glass``). Both keep the status bar's colour per editing mode. docs/start/suite.md, "Look".

``use_look(name)`` chooses the look, ``apply(window, setting)`` is the entry: the palette (the application's and the
window's) and the style sheet; ``colors()`` gives the look's values to whatever paints or styles on its own. Text
stands at 4.5 : 1 or more against its background in both schemes (``tests/suite/look/test_theme.py`` measures grabs).
"""

from __future__ import annotations

from string import Template

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication, QStyleFactory, QToolTip, QWidget

from ..widgets import qtlang
from . import behaviour, glass, winui, winuivalues

TOOLBOX, WINUI3 = "toolbox", winuivalues.LOOK  # the looks (the setting ``look``)
STYLES = {TOOLBOX: "Fusion", WINUI3: winui.BASE_STYLE}  # Qt's style under each look
MIN_CONTRAST = 4.5  # WCAG 2.1, 1.4.3: the least for text of normal size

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
        "warning": "#cc8800",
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
        "warning": "#8a5a00",  # the dark scheme's, darkened until it stands at 4.5 : 1 on the light backgrounds [I]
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
PAGE_BACKDROP = "#1e1e1e"  # behind a game's own page (a movie's frame): not a Toolbox surface, the same in both schemes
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
READABLE_KEYS = ("accent_text", "danger", "warning", "dim")  # the text colours ``corrected`` moves onto the surfaces
# A notice box (a warning a window shows above its content): background, text, border.
NOTICE = {
    "dark": {"bg": "#4a3c10", "text": "#f5e6b0", "edge": "#8a6d1a"},
    "light": {"bg": "#fff3cd", "text": "#664d03", "edge": "#e0c36a"},
}

_g_scheme = "dark"
_g_look = TOOLBOX
_g_winui: dict[str, str] = {}  # the WinUI 3 look's colours of the scheme and accent at the last ``apply``
_g_is_scheme_forced = False  # the application was told a scheme (the WinUI 3 look with a light or dark setting)
_g_style: behaviour.CBehaviourStyle | None = None  # the style this module made for the look in use
_g_is_plain = False  # Windows shows a contrast theme: the WinUI 3 look adds no colour of its own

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


SIZES = (90, 100, 115, 130, 150)  # the interface sizes Settings offers, in percent of the look's text size [I]
_g_base_pt: float | None = None  # the application font's size at the start: what a percent is of
_g_system_font: QFont | None = None  # the application's font at the start: the Toolbox look's
_g_percent = 100  # the interface size in use


def scheme() -> str:
    """The scheme in use, ``dark`` or ``light``."""
    return _g_scheme


def colors() -> dict[str, str]:
    """The colours of the look and scheme in use, by the keys of ``SCHEMES``: what a widget that paints or styles
    on its own takes its values from."""
    return _g_winui if _g_look == WINUI3 and _g_winui else SCHEMES[_g_scheme]


def looks() -> tuple[str, ...]:
    """The looks this system offers: the Toolbox's own everywhere, WinUI 3 where Qt has the style it stands on."""
    styles = {key.lower() for key in QStyleFactory.keys()}
    return (TOOLBOX, WINUI3) if STYLES[WINUI3].lower() in styles else (TOOLBOX,)


OPTIONS = {TOOLBOX: (), WINUI3: ("backdrop", "acrylic")}  # the settings each look has beyond its choice


def options(name: str) -> tuple[str, ...]:
    """The settings the look ``name`` has of its own (the window materials of WinUI 3); what a settings row asks
    instead of comparing with a look; empty for a name that is no look."""
    return OPTIONS.get(name, ())


def look() -> str:
    """The look in use."""
    return _g_look


def is_toolbox(name: str) -> bool:
    """Whether ``name`` is the Toolbox's own look (the one every system has); other modules ask this, not the name."""
    return name == TOOLBOX


def dress(window: QWidget) -> bool:
    """Give a top-level window the look's title bar and corners where the look has them (the WinUI 3 look's
    backdrop material); False where it has none. Its layers are tagged too (``behaviour.tag_surfaces``)."""
    behaviour.tag_surfaces(window)
    return glass.dress(window, _g_scheme == "dark")


def _use_style(app: QApplication) -> None:
    """Qt's style under the look in use, set where it is not the application's already. Both looks' styles answer
    the behaviour's hints (``behaviour``); this is the one place that sets the application's style."""
    global _g_style
    if _g_look == WINUI3:
        if not isinstance(_g_style, winui.CWinUiStyle) or app.style() is not _g_style:
            _g_style = winui.CWinUiStyle()
            app.setStyle(_g_style)
        return
    if _g_style is None or isinstance(_g_style, winui.CWinUiStyle) or app.style() is not _g_style:
        _g_style = behaviour.CBehaviourStyle(STYLES[TOOLBOX])  # the application deletes the style it had
        app.setStyle(_g_style)


def use_look(name: str, has_backdrop: bool = True, has_acrylic: bool = False) -> str:
    """Make ``name`` the look (one this system lacks counts as the Toolbox's): the application's style and font now,
    the colours at the next ``apply`` of each window; ``has_backdrop``: the WinUI 3 look's window backdrop is
    wanted, ``has_acrylic``: its pop-ups' too. The look in use."""
    global _g_look
    _g_look = name if name in looks() else TOOLBOX
    app = QApplication.instance()
    if isinstance(app, QApplication):
        _use_style(app)
        if _g_look == WINUI3 or _g_system_font is not None:  # the look's type, or the system's back after it
            _use_font()
    glass.want(_g_look == WINUI3 and has_backdrop, _g_look == WINUI3 and has_acrylic)
    return _g_look


def _luminance(color: QColor) -> float:
    parts = (color.redF(), color.greenF(), color.blueF())
    red, green, blue = (part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4 for part in parts)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: QColor | str, second: QColor | str) -> float:
    """The contrast of two opaque colours (WCAG 2.1): 1 for the same colour, 21 for black on white."""
    high, low = sorted((_luminance(QColor(first)), _luminance(QColor(second))), reverse=True)
    return (high + 0.05) / (low + 0.05)


def mixed(first: QColor | str, second: QColor | str, share: float) -> QColor:
    """``first`` with ``share`` (0 to 1) of ``second`` mixed in."""
    one, two = QColor(first), QColor(second)
    return QColor.fromRgbF(
        one.redF() + (two.redF() - one.redF()) * share,
        one.greenF() + (two.greenF() - one.greenF()) * share,
        one.blueF() + (two.blueF() - one.blueF()) * share,
    )


def readable(color: QColor | str, background: QColor | str, least: float = MIN_CONTRAST) -> QColor:
    """``color`` as a text colour on ``background``: itself when it stands at ``least`` : 1, else moved towards
    white or black (whichever the background is farther from) until it does."""
    end = QColor("#ffffff") if _luminance(QColor(background)) < 0.5 else QColor("#000000")
    steps = (mixed(color, end, step / 20) for step in range(21))
    return next((made for made in steps if contrast(made, background) >= least), end)


def winui_colors(scheme: str, palette: QPalette | None = None) -> dict[str, str]:
    """The WinUI 3 look's colours by the keys of ``SCHEMES`` (``winuivalues``), with the system's accent off
    ``palette`` (None: WinUI's default) and each text colour moved, where it needs it (a person's accent may), until
    it reads on the look's two surfaces, the base and the content layer."""
    accent = palette.color(QPalette.ColorRole.Accent).name() if palette is not None else ""
    made = winuivalues.colors(scheme, accent)
    corrected(made)
    made["checked_text"] = readable(made["checked_text"], made["accent"]).name()
    return made


def _readable_on(color: QColor | str, backgrounds: tuple[str, ...]) -> QColor:
    """``color`` moved until it reads on every one of ``backgrounds``."""
    made = QColor(color)
    for _round in range(len(backgrounds)):
        for background in backgrounds:
            made = readable(made, background)
    return made


def corrected(colors: dict[str, str]) -> dict[str, str]:
    """``colors`` (a look's table, changed in place) with each text colour moved, where it needs it, until it reads on
    the look's two surfaces, the base and the content layer: the correction both looks share."""
    for key in READABLE_KEYS:
        colors[key] = _readable_on(colors[key], (colors["bg"], colors["panel"])).name()
    return colors


for _made in SCHEMES.values():  # the Toolbox look's `dim` read 3.98 : 1 on its panels
    corrected(_made)


def text_style(key: str, is_bold: bool = False) -> str:
    """A style sheet that colours a label's text with the look's colour ``key`` (``danger``, ``warning``,
    ``accent_text``, ...), moved where needed until it reads on the window's background: what a widget sets on
    itself to mark a state. The emphasis is the look's: bold, or WinUI's semibold."""
    shown = readable(colors()[key], colors()["bg"]).name()
    weight = f" font-weight: {winui.SEMIBOLD};" if _g_look == WINUI3 else " font-weight: bold;"
    return f"color: {shown};" + (weight if is_bold else "")


def notice_style() -> str:
    """The style sheet of a notice box in the look and scheme in use (``NOTICE``, or WinUI's caution colours)."""
    notice = NOTICE[_g_scheme]
    if _g_look == WINUI3 and not _g_is_plain:
        found = winuivalues.surfaces(_g_scheme)
        notice = {"bg": found["notice_bg"], "text": found["notice_text"], "edge": found["notice_edge"]}
    return f"background: {notice['bg']}; color: {notice['text']}; padding: 6px; border: 1px solid {notice['edge']};"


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
    """The style sheet of the look in use, with a status bar rule per mode (``statusBar().setProperty("mode",
    ...)``). The WinUI 3 look's names only what its style does not draw (``winui.stylesheet``)."""
    modes = "".join(
        f'QStatusBar[mode="{k}"] {{ background: {color}; }}\n' for k, color in MODE_COLORS[_g_scheme].items()
    )
    if _g_look != WINUI3:
        return STYLE.substitute(SCHEMES[_g_scheme], mode_text=MODE_TEXT[_g_scheme]) + modes
    shown = {**colors(), **winuivalues.surfaces(_g_scheme)}
    return winui.stylesheet(shown, MODE_TEXT[_g_scheme], _g_percent, _g_is_plain) + modes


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
    """Set the application's text size to ``percent`` of the look's size (the Toolbox look: the size the
    application started with, the system's; the WinUI 3 look: WinUI's body size); every widget that sets no font of
    its own follows. The point size now in use; None without an application. A value that is no size offered
    (``SIZES``) counts as 100."""
    global _g_percent
    _g_percent = percent if percent in SIZES else 100
    winui.set_scale(_g_percent / 100.0)
    return _use_font()


def _use_font() -> float | None:
    """The application's font for the look and the interface size in use; the point size, None where it is left
    alone (no application, or the Toolbox look on a font sized in pixels)."""
    global _g_base_pt, _g_system_font
    app = QGuiApplication.instance()
    if not isinstance(app, QGuiApplication):
        return None
    font = QGuiApplication.font()
    if _g_base_pt is None:
        _g_base_pt = font.pointSizeF()
    if _g_look == WINUI3:
        if _g_system_font is None:
            _g_system_font = QFont(font)  # what the Toolbox look gets back
        font = winui.font(_g_system_font, QFontDatabase.families(), _g_percent)
        QToolTip.setFont(winui.caption(font))
    else:
        if _g_system_font is not None:  # the WinUI 3 look's family and tool tip size go
            font, _g_system_font = QFont(_g_system_font), None
            QToolTip.setFont(font)
        if _g_base_pt <= 0:  # a font sized in pixels: left as the system gives it
            QGuiApplication.setFont(font)
            return None
        font.setPointSizeF(_g_base_pt * _g_percent / 100.0)
    QGuiApplication.setFont(font)
    return font.pointSizeF()


def _follow_scheme(setting: str) -> None:
    """The WinUI 3 look draws in the scheme the setting names: the application is told a light or dark one and
    given back to the system's for ``system``, and when the Toolbox's own look (which has its palettes) returns."""
    global _g_is_scheme_forced
    hints = QGuiApplication.styleHints()
    is_forced = _g_look == WINUI3 and setting in ("light", "dark")
    if hints is None or not (is_forced or _g_is_scheme_forced):
        return
    hints.setColorScheme({"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}.get(setting, Qt.ColorScheme.Unknown)
                         if is_forced else Qt.ColorScheme.Unknown)  # fmt: skip
    _g_is_scheme_forced = is_forced


def apply(widget, setting: str = "system", has_backdrop: bool = False) -> str:
    """Give a top-level window (and everything it parents) the theme the setting means in the look in use; returns
    its scheme. The application takes the palette too: a widget made later, a dialog or a popup then starts from
    the theme's colours instead of the system's. ``has_backdrop``: the window is one that shows the WinUI 3
    look's backdrop where the system has it (the Toolbox's window and its dialogs)."""
    global _g_scheme, _g_winui, _g_is_plain
    _follow_scheme(setting)
    _g_scheme = resolve(setting)
    qtlang.install()  # Qt's own texts follow the interface language
    # The old sheet goes first, from a polished window: a styled window puts back the palette it had under its
    # first sheet when a sheet is applied again, and one not shown yet keeps its old sheet's rules for its children.
    # A live switch would otherwise leave colours of the scheme before.
    widget.ensurePolished()
    widget.setStyleSheet("")
    is_winui = _g_look == WINUI3
    colors = QPalette() if is_winui else palette()  # an empty one: the style's and the system's again
    if QGuiApplication.instance() is not None:
        QGuiApplication.setPalette(colors)
    widget.setPalette(colors)
    if is_winui:
        _g_is_plain = winui.is_high_contrast()
        _g_winui = winui_colors(_g_scheme, QGuiApplication.palette())
        winui.use("" if _g_is_plain else _g_winui["panel"], _g_scheme == "dark")
        behaviour.tag_surfaces(widget)
        if has_backdrop and not _g_is_plain:
            glass.dress(widget, _g_scheme == "dark")
        winui.layer(widget)
    else:
        winui.use("", _g_scheme == "dark")
        behaviour.tag_surfaces(widget)  # the same tags in both looks; only the WinUI 3 look draws a layer
        winui.unlayer(widget)
    widget.setStyleSheet(stylesheet())
    return _g_scheme
