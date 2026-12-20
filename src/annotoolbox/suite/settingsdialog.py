"""The settings window of the Toolbox (File > Settings, Ctrl+,): every setting in one window of pages - General (look,
theme, language, size, update check), Games and folders, Rendering (the 3D views' device, hardware acceleration, the
game's shipped shaders), a page per app that has settings (``extspecs.SSettingsRows``, from ``SAppSpec.settings``) and
Storage. ``CSettingsDialog(settings, parent, games, rows, current)`` asks for the folders of ``games`` (None: all) and
opens on the page ``current`` (a page key: the front app's); ``values()`` is what was set, ``applied(values)`` lets the
running program follow it.
"""

from __future__ import annotations

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..infra.i18n import N_, languages, tr
from ..othergames import installs
from ..render import nativelook, rhiview
from . import storagepage, theme
from .extspecs import SSettingsRows
from .settings import THEMES, CSettings, found_text, usable_workspace

OPTIONAL_INSTALL = N_("islands.game_install_optional")
REQUIRED_INSTALL = N_("islands.game_install")  # the optional one, for an application that needs the game
FOLDERS = (  # (settings key, label text; the {game} place takes the name of ``installs.GAMES[key]``)
    ("anno117", N_("islands.anno_117_install")),
    ("anno2070", N_("islands.anno_2070_install")),
    *((key, OPTIONAL_INSTALL) for key in installs.GAMES if key not in ("anno117", "anno2070")),
    ("mods", N_("islands.anno_117_mods_folder")),
    ("mods1800", N_("islands.anno_1800_mods_folder_build")),
    ("patch2205", N_("islands.anno_2205_folder_patch_build")),
    ("texture_intake", N_("settings.texture_intake")),
    ("workspace", N_("islands.workspace")),
)
THEME_LABELS = {
    "system": N_("islands.system_follows_windows"),
    "light": N_("islands.light"),
    "dark": N_("islands.dark"),
}
LOOK_LABELS = {theme.TOOLBOX: N_("settings.look_toolbox"), theme.WINDOWS11: N_("settings.look_windows11")}
GENERAL, GAMES, RENDERING, STORAGE = "general", "games", "rendering", "storage"  # the keys of the Toolbox's own pages


def folders_for(games: tuple[str, ...] | None) -> tuple:
    """The folders the settings ask for: all, or (an application restricted to ``games``) theirs and the workspace."""
    if games is None:
        return FOLDERS
    return tuple(
        (key, REQUIRED_INSTALL if label == OPTIONAL_INSTALL else label)
        for key, label in FOLDERS
        if key in games or key in ("workspace", "mods1800") or (key == "texture_intake" and "anno2070" in games)
    )


def applied(values: dict) -> None:
    """Let the running program follow saved ``values``: the look at once (the windows' theme is applied again by
    their owner), the game's shipped shaders as each view is made (the device and the hardware setting are read at
    the start)."""
    if "look" in values:
        theme.use_look(str(values["look"]), bool(values.get("backdrop", True)))
    if "interface_size" in values:
        theme.apply_size(int(values["interface_size"]))  # at once, in every window
    if "native_shaders" in values:
        from ..render import nativegpu  # the native GPU module: Windows only

        nativegpu.want(bool(values["native_shaders"]))


def ask(
    settings, parent=None, games: tuple[str, ...] | None = None, rows: tuple = (), current: str = ""
) -> dict | None:
    """The settings window shown to the person (the arguments are ``CSettingsDialog``'s): what was set, which the
    running program follows already (``applied``), or None when it was cancelled. The caller stores the values."""
    dialog = CSettingsDialog(settings, parent, games, rows=rows, current=current)
    if not dialog.exec():
        return None
    values = dialog.values()
    applied(values)
    return values


def _hint(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
    return label


def _add_hinted(form: QFormLayout, label: str, field: QWidget, hint: str = "") -> None:
    """A row of ``form`` with a short hint line under it (a choice that needs explaining)."""
    form.addRow(label, field)
    if hint:
        form.addRow("", _hint(hint))


class CSettingsDialog(QDialog):
    """The settings window (module docstring); one tab per kind of setting and per app that has settings."""

    def __init__(
        self,
        settings: CSettings,
        parent=None,
        games: tuple[str, ...] | None = None,
        rows: tuple[SSettingsRows, ...] = (),
        current: str = "",
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("central.menu.settings"))
        self.m_settings = settings
        self.m_edits: dict[str, QLineEdit] = {}
        self.m_choices: dict[str, QComboBox] = {}
        self.m_switches: dict[str, dict[str, QCheckBox]] = {}
        self.m_pages: dict[str, int] = {}  # a page's key: its tab
        self.m_tabs = QTabWidget()
        self._add_page(GENERAL, self._general_page(), tr("settings.page.general"))
        self._add_page(GAMES, self._folders_page(games), tr("settings.page.games"))
        self._add_page(RENDERING, self._rendering_page(), tr("settings.page.rendering"))
        for page in rows:
            if page.choices or page.switches:
                self._add_page(page.key, self._app_page(page), tr(page.title) if page.title else page.key)
        self.m_storage = storagepage.page(self.m_settings)  # the kept data: what it takes, its cap, clearing it
        self._add_page(STORAGE, self.m_storage, tr(storagepage.TAB_TITLE))  # last: it is no setting of an app
        self.show_page(current)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr("common.save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.m_tabs)
        layout.addWidget(buttons)
        self.resize(760, 0)

    def _add_page(self, key: str, page: QWidget, title: str) -> None:
        index = self.m_tabs.addTab(page, title)
        if key:
            self.m_pages[key] = index

    def show_page(self, key: str) -> bool:
        """Bring the page ``key`` to the front (an app's key for its page); False for a key no page has: the page
        in front stays."""
        if key not in self.m_pages:
            return False
        self.m_tabs.setCurrentIndex(self.m_pages[key])
        return True

    def page_key(self) -> str:
        """The key of the page in front ("" for one without a key)."""
        return next((key for key, index in self.m_pages.items() if index == self.m_tabs.currentIndex()), "")

    def _look_rows(self, form: QFormLayout) -> None:
        """The look and its backdrop switch: offered only where this system has a second look (``theme.looks``)."""
        self.m_look = QComboBox()
        for key in theme.looks():
            self.m_look.addItem(tr(LOOK_LABELS[key]), key)
        self.m_look.setCurrentIndex(max(0, self.m_look.findData(self.m_settings.look)))
        self.m_backdrop = QCheckBox(tr("settings.backdrop"))
        self.m_backdrop.setChecked(self.m_settings.backdrop)
        if self.m_look.count() < 2:
            return
        _add_hinted(form, tr("settings.look"), self.m_look, tr("settings.look_hint"))
        _add_hinted(form, "", self.m_backdrop, tr("settings.backdrop_hint"))
        self.m_backdrop.setEnabled(self.m_look.currentData() == theme.WINDOWS11)
        self.m_look.currentIndexChanged.connect(
            lambda _index: self.m_backdrop.setEnabled(self.m_look.currentData() == theme.WINDOWS11)
        )

    def _general_page(self) -> QWidget:
        page, form = QWidget(), QFormLayout()
        self._look_rows(form)
        self.m_theme = QComboBox()
        for key in THEMES:
            self.m_theme.addItem(tr(THEME_LABELS[key]), key)
        self.m_theme.setCurrentIndex(max(0, self.m_theme.findData(self.m_settings.theme)))
        form.addRow(tr("islands.theme"), self.m_theme)
        self.m_language = QComboBox()
        for code, name in languages().items():
            self.m_language.addItem(name, code)  # i18n: ok (each language's own name)
        self.m_language.setCurrentIndex(max(0, self.m_language.findData(self.m_settings.language)))
        _add_hinted(
            form, tr("common.language"), self.m_language, tr("islands.tip.language_apps_windows_change_applies")
        )
        self.m_size = QComboBox()
        for percent in theme.SIZES:
            self.m_size.addItem(f"{percent} %", percent)  # i18n: ok (a number)
        self.m_size.setCurrentIndex(max(0, self.m_size.findData(self.m_settings.interface_size)))
        _add_hinted(form, tr("settings.interface_size"), self.m_size, tr("settings.interface_size_hint"))
        self.m_check_updates = QCheckBox(tr("common.check_updates_start"))
        self.m_check_updates.setChecked(self.m_settings.check_updates)
        _add_hinted(form, "", self.m_check_updates, tr("settings.check_updates_hint"))
        page.setLayout(form)
        return page

    def _folders_page(self, games: tuple[str, ...] | None) -> QWidget:
        page, form = QWidget(), QFormLayout()
        for key, label in folders_for(games):
            edit = QLineEdit(getattr(self.m_settings, key))
            pick = QPushButton(tr("islands.browse"))
            pick.clicked.connect(lambda _=False, edit_field=edit: self._pick(edit_field))
            row = QHBoxLayout()
            row.addWidget(edit, 1)
            row.addWidget(pick)
            edit.setToolTip(found_text(edit.text()))  # off Windows: the launcher's library or prefix it came from
            form.addRow(tr(label, game=installs.GAMES[key].name if key in installs.GAMES else ""), row)
            self.m_edits[key] = edit
            if text := found_text(edit.text()):
                form.addRow("", QLabel(text))
        page.setLayout(form)
        return page

    def _rendering_page(self) -> QWidget:
        page, form = QWidget(), QFormLayout()
        self.m_renderer = QComboBox()
        self.m_renderer.addItem(tr("settings.renderer_automatic"), "")
        offered = rhiview.offered()
        for name in offered:
            self.m_renderer.addItem(rhiview.LABELS[name], name)
        stored = self.m_settings.renderer
        if stored and stored not in offered:  # kept as it is: a settings file from another machine
            self.m_renderer.addItem(tr("settings.renderer_missing", name=rhiview.LABELS.get(stored, stored)), stored)
        self.m_renderer.setCurrentIndex(max(0, self.m_renderer.findData(stored)))
        _add_hinted(form, tr("settings.renderer"), self.m_renderer, tr("settings.renderer_hint"))
        self.m_hardware = QCheckBox(tr("settings.hardware"))
        self.m_hardware.setChecked(self.m_settings.hardware)
        _add_hinted(form, "", self.m_hardware, tr("settings.hardware_hint"))
        self.m_native_shaders = QCheckBox(tr("islands.shipped_shaders"))  # the name of the island editor's switch
        self.m_native_shaders.setChecked(self.m_settings.native_shaders)
        if not nativelook.direct3d_here():
            self.m_native_shaders.setEnabled(False)
            self.m_native_shaders.setToolTip(tr("common.game_look_windows_only"))
        _add_hinted(form, "", self.m_native_shaders, tr("settings.native_shaders_hint"))
        page.setLayout(form)
        return page

    def _app_page(self, rows: SSettingsRows) -> QWidget:
        """An app's page from its rows: the drop-downs under their heading, then each group of switches."""
        page, form = QWidget(), QFormLayout()
        if rows.choices and rows.choices_title:
            form.addRow(QLabel(tr(rows.choices_title)))
        for key, label, options in rows.choices:
            combo = QComboBox()
            for value, text in options.items():
                combo.addItem(text, value)
            combo.setCurrentIndex(max(0, combo.findData(getattr(self.m_settings, key))))
            form.addRow(tr(label), combo)
            self.m_choices[key] = combo
        for key, switches in rows.switches:
            if rows.switches_title:
                form.addRow(QLabel(tr(rows.switches_title)))
            if rows.switches_hint:
                form.addRow("", _hint(tr(rows.switches_hint)))
            stored = getattr(self.m_settings, key)
            boxes = self.m_switches[key] = {}
            for name, (label, tip, *default) in switches.items():  # a third entry: the switch's state when not set
                box = QCheckBox(tr(label).replace("\n", " "))
                box.setChecked(bool(stored.get(name, default[0] if default else True)))
                box.setToolTip(tr(tip))
                form.addRow("", box)
                boxes[name] = box
        page.setLayout(form)
        return page

    def _pick(self, edit: QLineEdit) -> None:
        folder = QFileDialog.getExistingDirectory(self, tr("islands.choose_folder"), edit.text())
        if folder:
            edit.setText(folder)

    def _workspace(self) -> str:
        """The workspace as typed; an empty one (the current folder) is the default instead. A relative one is kept:
        the settings' problems say it."""
        typed = self.m_edits["workspace"].text().strip()
        return typed or str(usable_workspace(""))

    def values(self) -> dict:
        """The settings as the window shows them, by settings key (a dict-valued setting keeps its other entries)."""
        return {
            **{k: e.text().strip() for k, e in self.m_edits.items()},
            **({"workspace": self._workspace()} if "workspace" in self.m_edits else {}),
            "look": self.m_look.currentData() if self.m_look.count() > 1 else self.m_settings.look,
            "backdrop": self.m_backdrop.isChecked(),
            "theme": self.m_theme.currentData(),
            "language": self.m_language.currentData(),
            "interface_size": self.m_size.currentData(),
            "check_updates": self.m_check_updates.isChecked(),
            "renderer": self.m_renderer.currentData(),
            "hardware": self.m_hardware.isChecked(),
            "native_shaders": self.m_native_shaders.isChecked(),
            **{key: combo.currentData() for key, combo in self.m_choices.items()},
            **{
                key: {**getattr(self.m_settings, key), **{name: box.isChecked() for name, box in boxes.items()}}
                for key, boxes in self.m_switches.items()
            },
        }
