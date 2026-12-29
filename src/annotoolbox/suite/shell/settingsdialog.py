"""The Toolbox's settings (File > Settings, Ctrl+,): one page of tabs - General, Games and folders, Rendering, a tab per
app that has settings (``extspecs.SSettingsRows``) and Storage. docs/ux-design.md, F.5.

``CSettingsPage(settings, parent, games, rows, current, is_live)`` writes each change into ``settings`` at once, lets the
running program follow it (``applied``) and says it (``changed``); ``values()`` is what the controls show. ``games``
limits the folders asked for, ``current`` is the tab to open on. ``CSettingsDialog`` is the page in a window with Save and
Cancel, nothing written before Save (an app run alone); ``ask`` shows it.
"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ... import paths
from ...infra.i18n import N_, languages, tr
from ...othergames import installs
from ...render import nativelook, rhiview
from ..apps.extspecs import SSettingsRows
from ..background import CBackground
from ..look import theme
from ..settings import THEMES, CSettings, usable_workspace
from . import folderrow, storagepage

OPTIONAL_INSTALL = N_("islands.game_install_optional")
REQUIRED_INSTALL = N_("islands.game_install")  # the optional one, for an application that needs the game
GAME_LABELS = {"anno117": N_("islands.anno_117_install"), "anno2070": N_("islands.anno_2070_install")}
FOLDERS = (  # (settings key, label text; the {game} place takes the name of ``installs.GAMES[key]``), the games first
    *((key, GAME_LABELS.get(key, OPTIONAL_INSTALL)) for key in installs.GAMES),  # in the order of ``installs.GAMES``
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
LOOK_LABELS = {theme.TOOLBOX: N_("settings.look_toolbox"), theme.WINUI3: N_("settings.look_winui3")}
GENERAL, GAMES, RENDERING, STORAGE = "general", "games", "rendering", "storage"  # the keys of the Toolbox's own pages
PAGE_WIDTH_PX = 900  # the widest a tab's content gets
RESTART = ("language", "renderer", "hardware", "d3d12_debug")  # read at the start: the change says so under its control
DATA_DIR_ENV = "ANNO_LOCAL_DATA_DIR"  # names the data folder itself (``paths.local_data_dir``)
LOOK = ("look", "backdrop", "acrylic")  # the look and its materials are followed together
D3D12_DEBUG_LABELS = {  # the setting's value: its label
    "": N_("settings.d3d12_debug_off"),
    "1": N_("settings.d3d12_debug_layer"),
    "gpu": N_("settings.d3d12_debug_gpu"),
}


def debug_outside() -> tuple[str, str]:
    """The variable of the Direct3D 12 debug layer and what it is set to in the program's environment ("" when not)."""
    from ...render import nativegpu

    return nativegpu.DEBUG_ENV, os.environ.get(nativegpu.DEBUG_ENV, "")


def gpu_encoding() -> bool:
    """Whether this run encodes large textures on the graphics card (the first call probes each adapter, seconds)."""
    from ...models.textures import texturelayer

    return texturelayer.is_gpu_enabled()


def _same_folder(first: str, second: str) -> bool:
    return os.path.normcase(os.path.normpath(first)) == os.path.normcase(os.path.normpath(second))


def folder_source(game: str, folder: str) -> str:
    """Where a game's folder comes from, as a line: the folder is the one the game's variable (``installs.env_var``,
    read by the command line and the scripts) names, or the variable names another folder, or the folder is found on
    this machine or was set here. "" while the folder is empty and no variable is set."""
    var = installs.env_var(game)
    named = os.environ.get(var, "").strip()
    name = installs.GAMES[game].name
    if named and folder.strip() and _same_folder(named, folder):
        return tr("settings.source_env", game=name, var=var)
    if named:
        return tr("settings.source_env_other", game=name, var=var, folder=named)
    return tr("settings.source_machine", game=name) if folder.strip() else ""


def data_folder_note() -> str:
    """The caption of the data folder: that ``DATA_DIR_ENV`` set it, or was ignored (not absolute), or how to set it."""
    chosen = os.environ.get(DATA_DIR_ENV, "")
    if chosen and os.path.isabs(chosen):
        return tr("settings.data_folder_env", var=DATA_DIR_ENV)
    if chosen:
        return tr("settings.data_folder_relative", var=DATA_DIR_ENV)
    return tr("settings.data_folder_hint", var=DATA_DIR_ENV)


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
        theme.use_look(str(values["look"]), bool(values.get("backdrop", True)), bool(values.get("acrylic", False)))
    if "interface_size" in values:
        theme.apply_size(int(values["interface_size"]))  # at once, in every window
    if "native_shaders" in values:
        from ...render import nativegpu  # the native GPU module: Windows only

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


class CSettingsPage(QWidget):
    """The settings page (module docstring); one tab per kind of setting and per app that has settings."""

    changed = Signal(object)  # {settings key: value} of a change that was written and followed

    def __init__(
        self,
        settings: CSettings,
        parent=None,
        games: tuple[str, ...] | None = None,
        rows: tuple[SSettingsRows, ...] = (),
        current: str = "",
        is_live: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("central.menu.settings"))
        self.m_settings, self.m_is_live = settings, is_live
        self.m_edits: dict[str, QLineEdit] = {}
        self.m_choices: dict[str, QComboBox] = {}
        self.m_switches: dict[str, dict[str, QCheckBox]] = {}
        self.m_notes: dict[str, QLabel] = {}  # a setting's key: the line "takes effect at the next start"
        self.m_pages: dict[str, int] = {}  # a page's key: its tab
        self.m_tabs = QTabWidget()
        self.m_gpu_asked = False
        self.m_background = CBackground(self)
        self.m_tabs.currentChanged.connect(self._probe_gpu_encoding)
        self._add_page(GENERAL, self._general_page(), tr("settings.page.general"))
        self._add_page(GAMES, self._folders_page(games), tr("settings.page.games"))
        self._add_page(RENDERING, self._rendering_page(), tr("settings.page.rendering"))
        for page in rows:
            if page.choices or page.switches:
                self._add_page(page.key, self._app_page(page), tr(page.title) if page.title else page.key)
        self.m_storage = storagepage.page(self.m_settings)  # the kept data: what it takes, its cap, clearing it
        self._add_page(STORAGE, self.m_storage, tr(storagepage.TAB_TITLE))  # last: it is no setting of an app
        self.show_page(current)
        layout = QVBoxLayout(self)
        layout.addWidget(self.m_tabs)

    def _add_page(self, key: str, page: QWidget, title: str) -> None:
        """A tab; the content of a tab is kept to a readable width at the left, not stretched over the whole window."""
        if key != STORAGE:
            page.setMaximumWidth(PAGE_WIDTH_PX)
            holder = QWidget()
            row = QHBoxLayout(holder)
            row.addWidget(page, 100, Qt.AlignmentFlag.AlignTop)
            row.addStretch(1)
            page = holder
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

    # a change, at once
    def _apply(self, values: dict) -> None:
        """Write what changed into the settings, let the running program follow it and say it (``changed``). A page
        that is not live (``CSettingsDialog``) does nothing until its values are asked for."""
        if not self.m_is_live:
            return
        kept = {name: value for name, value in values.items() if self.m_settings.accepts(name, value)}
        for name, value in kept.items():
            self.m_settings.set_value(name, value)
        if not kept:
            return
        applied(kept)
        for name in kept:
            if (note := self.m_notes.get(name)) is not None:
                note.show()
        self.changed.emit(kept)

    def _row(self, form: QFormLayout, label: str, field: QWidget, hint: str = "", restart: str = "") -> None:
        """A row of ``form``: the control, its caption under it and, for a setting read at the start, the line that says
        a change takes effect then (shown once it was changed)."""
        column = QVBoxLayout()  # a layout, not a widget: the wrapped caption then gets the height of its lines
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(2)
        column.addWidget(field)
        if hint:
            column.addWidget(folderrow.caption(hint))
        if restart:
            note = self.m_notes[restart] = folderrow.caption(tr("settings.restart_needed"))
            note.hide()
            column.addWidget(note)
        form.addRow(label, column)

    def _watch_choice(self, key: str, combo: QComboBox) -> None:
        combo.currentIndexChanged.connect(lambda _index: self._apply({key: combo.currentData()}))

    def _watch_switch(self, key: str, box: QCheckBox) -> None:
        box.toggled.connect(lambda is_on: self._apply({key: is_on}))

    def _look_values(self) -> dict:
        return {
            "look": self.m_look.currentData() if self.m_look.count() > 1 else self.m_settings.look,
            "backdrop": self.m_backdrop.isChecked(),
            "acrylic": self.m_acrylic.isChecked(),
        }

    def _look_rows(self, form: QFormLayout) -> None:
        """The look and its two material switches: offered only where this system has a second look
        (``theme.looks``)."""
        self.m_look = QComboBox()
        for key in theme.looks():
            self.m_look.addItem(tr(LOOK_LABELS[key]), key)
        self.m_look.setCurrentIndex(max(0, self.m_look.findData(self.m_settings.look)))
        self.m_backdrop = QCheckBox(tr("settings.backdrop"))
        self.m_backdrop.setChecked(self.m_settings.backdrop)
        self.m_acrylic = QCheckBox(tr("settings.acrylic"))
        self.m_acrylic.setChecked(self.m_settings.acrylic)
        if self.m_look.count() < 2:
            return
        self._row(form, tr("settings.look"), self.m_look, tr("settings.look_hint"))
        self._row(form, "", self.m_backdrop, tr("settings.backdrop_hint"))
        self._row(form, "", self.m_acrylic, tr("settings.acrylic_hint"))
        self._follow_look()
        self.m_look.currentIndexChanged.connect(lambda _index: self._follow_look())
        self.m_look.currentIndexChanged.connect(lambda _index: self._apply(self._look_values()))
        for box in (self.m_backdrop, self.m_acrylic):
            box.toggled.connect(lambda _on: self._apply(self._look_values()))

    def _follow_look(self) -> None:
        """A material switch is on only while the chosen look has that option (``theme.options``)."""
        own = theme.options(self.m_look.currentData())
        self.m_backdrop.setEnabled("backdrop" in own)
        self.m_acrylic.setEnabled("acrylic" in own)

    def _general_page(self) -> QWidget:
        page, form = QWidget(), QFormLayout()
        self._look_rows(form)
        self.m_theme = QComboBox()
        for key in THEMES:
            self.m_theme.addItem(tr(THEME_LABELS[key]), key)
        self.m_theme.setCurrentIndex(max(0, self.m_theme.findData(self.m_settings.theme)))
        self._row(form, tr("islands.theme"), self.m_theme)
        self._watch_choice("theme", self.m_theme)
        self.m_language = QComboBox()
        for code, name in languages().items():
            self.m_language.addItem(name, code)  # i18n: ok (each language's own name)
        self.m_language.setCurrentIndex(max(0, self.m_language.findData(self.m_settings.language)))
        self._row(
            form,
            tr("common.language"),
            self.m_language,
            tr("islands.tip.language_apps_windows_change_applies"),
            restart="language",
        )
        self._watch_choice("language", self.m_language)
        self.m_size = QComboBox()
        for percent in theme.SIZES:
            self.m_size.addItem(f"{percent} %", percent)  # i18n: ok (a number)
        self.m_size.setCurrentIndex(max(0, self.m_size.findData(self.m_settings.interface_size)))
        self._row(form, tr("settings.interface_size"), self.m_size, tr("settings.interface_size_hint"))
        self._watch_choice("interface_size", self.m_size)
        self.m_check_updates = QCheckBox(tr("common.check_updates_start"))
        self.m_check_updates.setChecked(self.m_settings.check_updates)
        self._row(form, "", self.m_check_updates, tr("settings.check_updates_hint"))
        self._watch_switch("check_updates", self.m_check_updates)
        self.m_data_folder = QLabel(str(paths.local_data_dir()))
        self.m_data_folder.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.m_data_folder.setWordWrap(True)
        self._row(form, tr("settings.data_folder"), self.m_data_folder, data_folder_note())
        page.setLayout(form)
        return page

    def _folders_page(self, games: tuple[str, ...] | None) -> QWidget:
        """The games (one row each, with Find installed games) and the other folders, as rows of the one folder row."""
        page, column = QWidget(), QVBoxLayout()
        wanted = folders_for(games)
        labels = {key: tr(label, game=installs.GAMES[key].name) for key, label in wanted if key in installs.GAMES}
        self.m_games = folderrow.CGameFolders(self.m_settings, tuple(labels), labels, is_live=self.m_is_live)
        self.m_games.folder_changed.connect(lambda key, text: self._apply({key: text}))
        column.addWidget(self.m_games)
        self.m_folder_rows = dict(self.m_games.m_rows)
        self.m_sources = {key: folderrow.caption("") for key in labels}
        for key, caption in self.m_sources.items():
            column.addWidget(caption)
            self._show_source(key, getattr(self.m_settings, key))
        self.m_games.folder_changed.connect(self._show_source)
        for key, label in wanted:
            if key not in installs.GAMES:
                row = folderrow.CFolderRow(key, tr(label), getattr(self.m_settings, key))
                row.changed.connect(self._folder_changed)
                self.m_folder_rows[key] = row
                column.addWidget(row)
        folderrow.align_names(self.m_folder_rows.values())  # the games' rows and the others start at one place
        self.m_edits = {key: row.m_edit for key, row in self.m_folder_rows.items()}
        column.addStretch(1)
        page.setLayout(column)
        return page

    def _show_source(self, key: str, folder: str) -> None:
        """The line under the games: where ``key``'s folder comes from (``folder_source``); none for an empty one."""
        text = folder_source(key, folder)
        caption = self.m_sources[key]
        caption.setText(text)
        caption.setVisible(bool(text))

    def _folder_changed(self, key: str, text: str) -> None:
        """A folder row was left: the workspace is never empty (an empty one is the default instead)."""
        if key == "workspace":
            text = self._workspace()
            self.m_folder_rows[key].set_text(text)
        self._apply({key: text})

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
        self._row(form, tr("settings.renderer"), self.m_renderer, tr("settings.renderer_hint"), restart="renderer")
        self._watch_choice("renderer", self.m_renderer)
        self.m_hardware = QCheckBox(tr("settings.hardware"))
        self.m_hardware.setChecked(self.m_settings.hardware)
        self._row(form, "", self.m_hardware, tr("settings.hardware_hint"), restart="hardware")
        self._watch_switch("hardware", self.m_hardware)
        self.m_native_shaders = QCheckBox(tr("islands.shipped_shaders"))  # the name of the island editor's switch
        self.m_native_shaders.setChecked(self.m_settings.native_shaders)
        if not nativelook.direct3d_here():
            self.m_native_shaders.setEnabled(False)
            self.m_native_shaders.setToolTip(tr("common.game_look_windows_only"))
        self._row(form, "", self.m_native_shaders, tr("settings.native_shaders_hint"))
        self._watch_switch("native_shaders", self.m_native_shaders)
        self._debug_row(form)
        self.m_gpu_encode = QLabel(tr("settings.gpu_encode_pending"))
        self._row(form, tr("settings.gpu_encode"), self.m_gpu_encode, tr("settings.gpu_encode_hint"))
        page.setLayout(form)
        return page

    def _probe_gpu_encoding(self, index: int) -> None:
        """The first time the Rendering tab is in front: ask in the background (the probe runs texconv on each adapter,
        about six seconds, the first time in a run) whether the textures encode on the graphics card."""
        if index != self.m_pages.get(RENDERING, -1) or self.m_gpu_asked:  # the first tab is added before Rendering
            return
        self.m_gpu_asked = True

        def ask_card() -> bool:
            try:
                return gpu_encoding()
            except OSError:
                return False  # a texconv that does not run: the processor encodes

        self.m_background.run(ask_card, self._show_gpu_encoding)

    def _show_gpu_encoding(self, is_on: object) -> None:
        """On the GUI thread; a probe that failed otherwise (the result is its exception) counts as the processor."""
        self.m_gpu_encode.setText(tr("settings.gpu_encode_on") if is_on is True else tr("settings.gpu_encode_off"))

    def _debug_row(self, form: QFormLayout) -> None:
        """The Direct3D 12 debug layer's switch; a variable set outside the program (``debug_outside``) wins over it
        and the caption says so."""
        self.m_d3d12_debug = QComboBox()
        for value, label in D3D12_DEBUG_LABELS.items():
            self.m_d3d12_debug.addItem(tr(label), value)
        self.m_d3d12_debug.setCurrentIndex(max(0, self.m_d3d12_debug.findData(self.m_settings.d3d12_debug)))
        hint = tr("settings.d3d12_debug_hint")
        name, outside = debug_outside()
        if outside and outside != self.m_settings.d3d12_debug:
            hint = f"{hint} {tr('settings.d3d12_debug_env', name=name, value=outside)}"
        self._row(form, tr("settings.d3d12_debug"), self.m_d3d12_debug, hint, restart="d3d12_debug")
        self._watch_choice("d3d12_debug", self.m_d3d12_debug)

    def _app_page(self, rows: SSettingsRows) -> QWidget:
        """An app's page from its rows: the drop-downs under their heading, then each group of switches."""
        page, form = QWidget(), QFormLayout()
        if rows.choices and rows.choices_title:
            form.addRow(QLabel(tr(rows.choices_title)))
        for key, label, options in rows.choices:
            combo = QComboBox()
            for value, text in options.items():
                combo.addItem(text, value)
            combo.setCurrentIndex(max(0, combo.findData(self.m_settings.value(key))))
            self._row(form, tr(label), combo)
            self.m_choices[key] = combo
            self._watch_choice(key, combo)
        for key, switches in rows.switches:
            if rows.switches_title:
                form.addRow(QLabel(tr(rows.switches_title)))
            if rows.switches_hint:
                form.addRow("", folderrow.caption(tr(rows.switches_hint)))
            stored = self.m_settings.value(key)
            boxes = self.m_switches[key] = {}
            for name, (label, tip, *default) in switches.items():  # a third entry: the switch's state when not set
                box = QCheckBox(tr(label).replace("\n", " "))
                box.setChecked(bool(stored.get(name, default[0] if default else True)))
                box.setToolTip(tr(tip))
                form.addRow("", box)
                boxes[name] = box
                box.toggled.connect(lambda _on, key=key: self._apply({key: self._switch_values(key)}))
        page.setLayout(form)
        return page

    def _switch_values(self, key: str) -> dict:
        """A group of switches: the setting's other entries as they are, these as shown."""
        return {**self.m_settings.value(key), **{name: box.isChecked() for name, box in self.m_switches[key].items()}}

    def _workspace(self) -> str:
        """The workspace as typed; an empty one (the current folder) is the default instead. A relative one is kept:
        the settings' problems say it."""
        typed = self.m_edits["workspace"].text().strip()
        return typed or str(usable_workspace(""))

    def values(self) -> dict:
        """The settings as the page shows them, by settings key (a dict-valued setting keeps its other entries)."""
        return {
            **{k: e.text().strip() for k, e in self.m_edits.items()},
            **({"workspace": self._workspace()} if "workspace" in self.m_edits else {}),
            **self._look_values(),
            "theme": self.m_theme.currentData(),
            "language": self.m_language.currentData(),
            "interface_size": self.m_size.currentData(),
            "check_updates": self.m_check_updates.isChecked(),
            "renderer": self.m_renderer.currentData(),
            "hardware": self.m_hardware.isChecked(),
            "native_shaders": self.m_native_shaders.isChecked(),
            "d3d12_debug": self.m_d3d12_debug.currentData(),
            **{key: combo.currentData() for key, combo in self.m_choices.items()},
            **{key: self._switch_values(key) for key in self.m_switches},
        }


class CSettingsDialog(QDialog):
    """The page in a window with Save and Cancel: nothing is written into the settings; ``values()`` is what was set.
    The page's own names (``m_edits``, ``m_tabs`` ...) are reachable on the dialog."""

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
        self.m_page = CSettingsPage(settings, self, games, rows, current, is_live=False)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr("common.save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.m_page)
        layout.addWidget(buttons)
        self.resize(760, 0)

    def __getattr__(self, name: str):
        if name == "m_page" or not name.startswith("m_"):
            raise AttributeError(name)
        return getattr(self.m_page, name)

    def values(self) -> dict:
        return self.m_page.values()

    def show_page(self, key: str) -> bool:
        return self.m_page.show_page(key)

    def page_key(self) -> str:
        return self.m_page.page_key()
