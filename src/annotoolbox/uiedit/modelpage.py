"""The view model and signals lenses of the UI editor's window (Qt): the Data sources dock's two further tabs.

**View model** lists the fields of ours (declared in the project) with their wiring state, the request to the helper
library for each, and the sample sets that stand in for a screen's data. **Signals** lists the script list's readouts,
each with the fields of ours that name it. ``install`` makes the tabs, ``opened`` reads the project's model and sets,
``refresh`` fills both for the open file. docs/apps/ui-editor.md, "View model and signals".
"""

from __future__ import annotations

import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QMenu,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..formats import phoenixfields
from ..infra.i18n import tr
from ..suite import carry
from ..uiengine import bindings, operators, projectpart, samplesets, uifiles, viewmodels, wiring
from . import bindingdialogs, designselect, projectfiles
from .bindingdialogs import PROPERTY_KINDS, property_spec

TITLE = "ui.dialog_title"
NAME_ROLE = Qt.ItemDataRole.UserRole


class CWiringPage(QWidget):
    """Our fields with their wiring state, and the sample sets."""

    declare = Signal()
    request = Signal(str)
    seen = Signal(str)
    remove = Signal(str)
    save_set = Signal()
    apply_set = Signal(str)
    own_tab = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.m_tree = QTreeWidget()
        self.m_tree.setColumnCount(4)
        self.m_tree.setHeaderLabels([tr("common.name"), tr("ui.type"), tr("ui.wiring_state"), tr("ui.wiring_signal")])
        self.m_sets = QComboBox()
        self.m_buttons: dict[str, QPushButton] = {}
        self.m_sets_row = QWidget()
        buttons = QHBoxLayout()
        for text, slot in (
            (tr("ui.wiring_declare"), self.declare.emit),
            (tr("ui.wiring_copy_request"), lambda: self._with_field(self.request)),
            (tr("ui.wiring_mark_seen"), lambda: self._with_field(self.seen)),
            (tr("ui.wiring_remove"), lambda: self._with_field(self.remove)),
        ):
            button = QPushButton(text)
            button.clicked.connect(slot)
            buttons.addWidget(button)
            self.m_buttons[text] = button
        sets = QHBoxLayout(self.m_sets_row)
        sets.setContentsMargins(0, 0, 0, 0)
        sets.addWidget(self.m_sets, 1)
        for text, slot in (
            (tr("ui.sets_apply"), lambda: self.m_sets.currentText() and self.apply_set.emit(self.m_sets.currentText())),
            (tr("ui.sets_save"), self.save_set.emit),
        ):
            button = QPushButton(text)
            button.clicked.connect(slot)
            sets.addWidget(button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.m_tree, 1)
        layout.addLayout(buttons)
        layout.addWidget(self.m_sets_row)
        self.m_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.m_tree.customContextMenuRequested.connect(self._menu)
        self.m_is_in_tab = False

    def set_in_tab(self) -> None:
        """The page as a tab of its own: declare, copy the request and remove only (no seen mark, no sample sets)."""
        self.m_is_in_tab = True
        self.m_sets_row.hide()
        self.m_buttons[tr("ui.wiring_mark_seen")].hide()

    def _menu(self, position) -> None:
        if self.m_is_in_tab:
            return
        menu = QMenu(self)
        menu.addAction(tr("ui.wiring_own_tab"), self.own_tab.emit)
        menu.exec(self.m_tree.viewport().mapToGlobal(position))

    def _with_field(self, signal) -> None:
        item = self.m_tree.currentItem()
        name = item.data(0, NAME_ROLE) if item is not None else None
        if name:
            signal.emit(name)

    def rows(self) -> list[tuple[str, str, str, str]]:
        """The rows shown now (name, type, state, signal)."""
        found = []
        for number in range(self.m_tree.topLevelItemCount()):
            item = self.m_tree.topLevelItem(number)
            if item is not None:
                found.append(tuple(item.text(column) for column in range(4)))
        return found

    def show_fields(self, rows: list[tuple[str, str, str, str]], sets: list[str]) -> None:
        """``rows``: name, type, wiring state and signal of each field of ours."""
        self.m_tree.clear()
        for name, type_name, state, signal in rows:
            item = QTreeWidgetItem([name, type_name, state, signal])
            item.setData(0, NAME_ROLE, name)
            self.m_tree.addTopLevelItem(item)
        self.m_sets.clear()
        self.m_sets.addItems(sets)


class CSignalsPage(QTreeWidget):
    """The script list's readouts, each with the fields of ours that name it."""

    def __init__(self) -> None:
        super().__init__()
        self.setColumnCount(3)
        self.setHeaderLabels([tr("ui.signal_call"), tr("ui.signal_sets"), tr("ui.wiring_state")])

    def show_signals(self, rows: list[tuple[str, str, str, str]]) -> None:
        """``rows``: the call, the fields it sets, the state and the doc of each readout."""
        self.clear()
        for call, sets, state, doc in rows:
            item = QTreeWidgetItem([call, sets, state])
            item.setToolTip(0, doc)
            self.addTopLevelItem(item)


def install(window) -> None:
    """The tabs of the Data sources dock: the data sources, the view model, the signals."""
    window.wiring_page, window.signals_page = CWiringPage(), CSignalsPage()
    window.model_tabs = QTabWidget()
    window.model_tabs.addTab(window.vm, tr("ui.data_sources"))
    window.model_tabs.addTab(window.wiring_page, tr("ui.view_model_page"))
    window.model_tabs.addTab(window.signals_page, tr("ui.signals_page"))
    window.m_own_model, window.m_sample_sets = wiring.COwnModel(), samplesets.CSampleSets()
    window.vm.load_scripts.connect(lambda: window._when_idle(lambda: refresh(window)))  # a script list was loaded
    page = window.wiring_page
    page.declare.connect(lambda: declare(window))
    page.request.connect(lambda name: copy_request(window, name))
    page.seen.connect(lambda name: mark_seen(window, name))
    page.remove.connect(lambda name: _changed(window, lambda: window.m_own_model.remove(name)))
    page.save_set.connect(lambda: save_set(window))
    page.apply_set.connect(lambda name: apply_set(window, name))
    from . import modeltab  # after this module: the tab's page is this module's class

    modeltab.install(window)
    page.own_tab.connect(lambda: modeltab.open_tab(window))


def _paths(window):
    project, key = window.project(), window.game.m_key
    return projectpart.sidecar(project, key, "ownmodel"), projectpart.sidecar(project, key, "samplesets")


def opened(window, project, key: str) -> None:
    """The project's fields of ours and sample sets for the game that was just opened."""
    window.m_own_model = wiring.COwnModel.load(projectpart.sidecar(project, key, "ownmodel"))
    window.m_sample_sets = samplesets.CSampleSets.load(projectpart.sidecar(project, key, "samplesets"))


def _changed(window, change) -> None:
    change()
    model_path, _sets = _paths(window)
    try:
        window.m_own_model.save(model_path)
    except carry.CProjectFileError as exc:  # the change stays in the window
        projectfiles.tell_refused(window, exc)
    refresh(window)


def copy_request(window, name: str) -> None:
    QGuiApplication.clipboard().setText(window.m_own_model.request(name))


def declare(window, name: str = "", doc=None) -> str | None:
    """A field of ours: a custom property in ``doc`` (the open file) and the record of it with the signal it should be
    set by (a request to the helper library). ``name`` is offered first. Gives the field's name, None when cancelled or
    refused."""
    target = doc or window.doc
    if target is None:
        return None
    name, accepted = QInputDialog.getText(window, tr(TITLE), tr("ui.custom_propertys_name"), text=name)
    if not accepted or not name.strip():
        return None
    kind, accepted = QInputDialog.getItem(window, tr(TITLE), tr("ui.its_type"), PROPERTY_KINDS, 2, False)
    if not accepted:
        return None
    calls = sorted(wiring.signals_of(window.m_scripts))
    signal, accepted = QInputDialog.getItem(window, tr(TITLE), tr("ui.wiring_signal_ask"), ["", *calls], 0, True)
    if not accepted:
        return None
    try:
        _changed(window, lambda: window.m_own_model.declare(wiring.SOwnField(name.strip(), kind, signal.strip())))
    except ValueError:
        QMessageBox.warning(window, tr(TITLE), tr("ui.wiring_taken", name=name))
        return None
    spec = property_spec(name.strip(), kind)
    window._edit(
        lambda edited: edited.add_property(*spec), target
    )  # the field is a custom property the screen can bind to
    return name.strip()


def mark_seen(window, name: str) -> None:
    build = getattr(getattr(window, "game_data", None), "m_build", None) or ""
    if not build:
        window.statusBar().showMessage(tr("ui.wiring_build_unknown"))
        return
    _changed(window, lambda: window.m_own_model.mark_seen(name, build, datetime.date.today().isoformat()))


def save_set(window) -> None:
    if window.doc is None:
        return
    name, accepted = QInputDialog.getText(window, tr(TITLE), tr("ui.sets_name"))
    if accepted and name.strip():
        window.m_sample_sets.capture(name.strip(), window.m_samples, window.doc.m_key)
        try:
            window.m_sample_sets.save(_paths(window)[1])
        except carry.CProjectFileError as exc:  # the set stays in the window
            projectfiles.tell_refused(window, exc)
        refresh(window)


def apply_set(window, name: str) -> None:
    """A set stands in for the open file's data: its values are put under the file and the preview shows them."""
    if window.doc is None:
        return
    window.m_sample_sets.apply(name, window.m_samples, window.doc.m_key)
    window.m_samples.save()
    window._redraw()
    window.statusBar().showMessage(tr("ui.sets_applied", name=name))


def refresh(window) -> None:
    """Fill the view model and signals tabs from the project's model and the loaded script list."""
    if window.game is None:
        return
    calls = wiring.signals_of(window.m_scripts)
    own = window.m_own_model
    window.wiring_page.show_fields(
        [
            (each.name, each.type, tr(wiring.STATE_NAMES[wiring.state_of(each, calls)]), each.signal)
            for each in own.m_fields.values()
        ],
        window.m_sample_sets.names(),
    )
    rows = []
    for readout in window.m_scripts.readouts() if window.m_scripts is not None else []:
        setters = wiring.setters_of(own, readout.call)
        rows.append((readout.call, ", ".join(setters), tr(wiring.STATE_NAMES[wiring.WIRED]), readout.doc))
    window.signals_page.show_signals(rows)
    tab = getattr(window, "model_tab_page", None)
    if tab is not None and tab.isVisibleTo(window):
        tab.show_fields(window.wiring_page.rows(), [])


def show_models(window) -> None:
    """The Data sources tab: the scene's data class, the field ids the open file reads and the script list's readouts."""
    if window.game is None or window.doc is None:
        return
    guess = window.game.m_models.class_for_scene(window.doc.m_key) if not uifiles.is_guid(window.doc.m_key) else None
    reads, seen = [], set()
    for binding in bindings.read(window.doc.m_root).bindings:
        for end in binding.sources:
            if end.kind == "path" and end.mode == bindings.SELF and len(end.ids) > 1 and tuple(end.ids) not in seen:
                seen.add(tuple(end.ids))
                reads.append((window._describe_end(end), list(end.ids)))
    window.vm.show_models(window.game.m_models, guess, reads, window.m_names.m_names, window.m_scripts)


def name_id(window, uid: int, name: str) -> None:
    """A field id named by the person: kept in the project, and every path that shows it says it again."""
    window.m_names.set(uid, name)
    window.m_names.save()
    window.m_namer.m_names.clear()
    window.m_namer.m_names.update(window.m_names.short())
    window._show_doc()


def load_scripts(window) -> None:
    """Load a script list (the library's readouts) chosen by the person."""
    path, _ = QFileDialog.getOpenFileName(window, tr("ui.script_list"), "", tr("ui.script_lists_json"))
    if path:
        try:
            window.m_scripts = viewmodels.CScriptList.read(Path(path))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(window, tr(TITLE), tr("common.path_not_read_error", path=path, error=exc))
            return
        show_models(window)


def add_readout(window, readout: viewmodels.SReadout) -> None:
    """A readout of the script list added to the open file as a custom property of its kind."""
    kind = (readout.returns or ("number",))[0]
    property_type, code = {"boolean": (0, phoenixfields.BOOL), "string": (4, phoenixfields.STRING)}.get(
        kind, (3, phoenixfields.FLOAT)
    )
    window._edit_open(
        lambda doc: doc.add_property(
            readout.name, property_type, code, {phoenixfields.BOOL: False, phoenixfields.STRING: ""}.get(code, 0.0)
        )
    )


def bind_read(window, path: list[int]) -> None:
    """A field the file reads already, bound to a built-in property of the selected element."""
    is_own = designselect.edited_doc(window) is window.doc  # the fields read are the open file's
    if window.m_selected is None or not window.m_selected.guid or not is_own:
        window.statusBar().showMessage(tr("ui.select_element_preview_list_first"))
        return
    target = bindingdialogs.ask_bind_read(window, window.m_selected)
    if target is not None:
        source_end = bindings.SEndSpec("path", None, tuple(path))
        target_end = bindings.SEndSpec.on(window.m_selected, (target.uid,))
        window._edit_open(lambda doc: doc.add_binding([source_end], [target_end], operators.ASSIGN))
