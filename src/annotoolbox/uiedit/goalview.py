"""The goal meter of the UI editor's window (Qt): what the open file still reaches of the game's own content, by kind, each
file with the file of ours that names it, and "Replace with our own" on a widget file.

``CGoalView`` is the second tab of the Contract dock; ``show(window)`` fills it (only while the dock is open, and again
only when the file changed); ``replace(window, guid)`` swaps the open file's containers that place a file of the game for a
file of ours that fits (``uiengine.goalmeter.compatibility``). The content named by value is not counted, and the first
line says so. docs/apps/ui-editor.md, "The goal meter".
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QInputDialog, QMenu, QMessageBox, QTreeWidget, QTreeWidgetItem

from ..infra.i18n import N_, tr
from ..suite.apps import features
from ..uiengine import byname, goalmeter

TITLE = "ui.dialog_title"
GUID_ROLE = Qt.ItemDataRole.UserRole
NAME_KINDS = {
    byname.TEXT: N_("ui.goal_names_text"),
    byname.PICTURE: N_("ui.goal_names_picture"),
    byname.SOUND: N_("ui.goal_names_sound"),
}
SOURCES = {
    "table": N_("ui.replace_source_table"),
    "item": N_("ui.replace_source_item"),
    "file": N_("ui.replace_source_file"),
}


class CGoalView(QTreeWidget):
    """A line with the count, a group per kind, a row per file. ``replace_asked(guid)``: a widget file's menu choice."""

    replace_asked = Signal(str)
    whole_changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setAccessibleName(tr("ui.a11y_goal"))
        self.setHeaderHidden(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)
        self.m_stamp: tuple | None = None
        self.m_whole = False  # count every file of the project, not only the open one

    def show_meter(self, meter: goalmeter.SMeter) -> None:
        self.clear()
        note = tr("ui.goal_run_time_not_counted") if meter.by_name_counted else tr("ui.goal_by_name_not_counted")
        self.addTopLevelItem(QTreeWidgetItem([tr("ui.goal_count", n=meter.total()) + " " + note]))
        by_kind: dict[str, QTreeWidgetItem] = {}
        for each in sorted(meter.reached, key=lambda reach: (reach.kind, reach.title.lower(), reach.guid)):
            parent = by_kind.get(each.kind)
            if parent is None:
                parent = by_kind[each.kind] = QTreeWidgetItem([f"{each.kind}: {meter.by_kind()[each.kind]}"])
                self.addTopLevelItem(parent)
            child = QTreeWidgetItem([tr("ui.goal_row", title=each.title or each.guid, referrer=each.referrer)])
            child.setToolTip(0, each.guid)
            child.setData(0, GUID_ROLE, each.guid if meter.is_replaceable(each) else "")
            parent.addChild(child)
        self._by_name(meter)
        for parent in by_kind.values():
            parent.setExpanded(True)

    def _by_name(self, meter: goalmeter.SMeter) -> None:
        """A group per kind of the game's names the file writes by value, each name with the widget that holds it."""
        counts = byname.counts(meter.by_name)
        for kind in (byname.TEXT, byname.PICTURE, byname.SOUND):
            names = sorted(
                (each for each in meter.by_name if each.kind == kind), key=lambda each: (each.value, each.where)
            )
            if not names:
                continue
            parent = QTreeWidgetItem([tr(NAME_KINDS[kind], n=counts[kind])])
            for each in names:
                child = QTreeWidgetItem([tr("ui.goal_name_row", value=each.value, where=each.where or each.referrer)])
                child.setData(0, GUID_ROLE, "")
                parent.addChild(child)
            self.addTopLevelItem(parent)
            parent.setExpanded(True)

    def say(self, text: str) -> None:
        self.clear()
        self.addTopLevelItem(QTreeWidgetItem([text]))

    def _menu(self, position) -> None:
        item = self.itemAt(position)
        guid = item.data(0, GUID_ROLE) if item is not None else ""
        menu = QMenu(self)
        if guid:
            menu.addAction(tr("ui.replace_with_ours"), lambda: self.replace_asked.emit(guid))
        whole = menu.addAction(tr("ui.goal_whole"))
        whole.setCheckable(True)
        whole.setChecked(self.m_whole)
        whole.toggled.connect(self.set_whole)
        menu.exec(self.viewport().mapToGlobal(position))

    def set_whole(self, is_whole: bool) -> None:
        self.m_whole = is_whole
        self.m_stamp = None
        self.whole_changed.emit()


def provider(window):
    return next(
        (spec for spec in features.extensions(features.UI_GOALS).values() if window.m_source.key in spec.kinds), None
    )


def show(window) -> None:
    """Fill the goal tab for the open file; skipped while the dock is closed and while the file is as it was."""
    dock = window.docks.get("Contract")
    if dock is None or not dock.isVisible() or window.doc is None or window.game is None:
        return
    view, spec, doc = window.goal, provider(window), window.doc
    if spec is None:
        view.say(tr("ui.goal_none"))
        return
    stamp = (doc.m_key, doc.m_undo.version(), view.m_whole)
    if stamp == view.m_stamp:
        return
    try:
        meter = _meter(window, spec)
    except (KeyError, OSError, ValueError) as error:
        view.say(tr("ui.goal_unread", error=error))
        view.m_stamp = None
        return
    view.m_stamp = stamp
    view.show_meter(meter)


def _meter(window, spec) -> goalmeter.SMeter:
    """The open file's meter, or every scene and widget file of the project merged (the open one as it is now)."""
    files, doc, data = window.game.m_files, window.doc, getattr(window, "game_data", None)
    if not window.goal.m_whole:
        return spec.reach(files, doc.m_key, doc.to_bytes(), data)
    keys = [
        key for key, entry in files.m_entries.items() if key in files.m_extra and (entry.kind == "WI" or entry.is_scene)
    ]
    keys = sorted({*keys, doc.m_key})
    return goalmeter.merged(
        [spec.reach(files, key, doc.to_bytes() if key == doc.m_key else files.read(key), data) for key in keys]
    )


def options(window, guid: str, spec) -> list[tuple[str, str, str, dict]]:
    """The files of ours that might stand for ``guid``: the provider's choice, our items, the project's widget files."""
    files, taken = window.game.m_files, {guid, window.doc.m_key}
    found: list[tuple[str, str, str]] = []
    mapped = spec.replacements().get(guid)
    if mapped:
        found.append((mapped, files.title(mapped), "table"))
    found += [(item.guid, item.name, "item") for item in window.game.m_items.m_items.values()]
    found += [
        (key, files.title(key), "file")
        for key, entry in files.m_entries.items()
        if key in files.m_extra and entry.kind == "WI"
    ]
    out, seen = [], set(taken)
    for key, title, source in found:
        root = files.root(key) if key not in seen else None
        if root is not None:
            seen.add(key)
            out.append((key, title, source, root))
    return out


def replace(window, guid: str) -> None:
    """Swap each container of the open file that places the file ``guid`` for a file of ours that fits."""
    spec, game = provider(window), window.game
    instances = goalmeter.instances_of(window.m_top, guid)
    theirs = game.m_files.root(guid) if game is not None else None
    if spec is None or game is None or theirs is None or not instances:
        window.statusBar().showMessage(tr("ui.replace_not_here"))
        return
    found = goalmeter.candidates(window.doc.m_root, instances, theirs, options(window, guid, spec))
    if not found:
        window.statusBar().showMessage(tr("ui.replace_none_of_ours"))
        return
    labels = [
        f"{each.title or each.guid} ({tr(SOURCES[each.source])}"
        + (")" if each.fits else f"; {tr('ui.replace_does_not_fit', n=len(each.problems))})")
        for each in found
    ]
    text, accepted = QInputDialog.getItem(window, tr(TITLE), tr("ui.replace_choose"), labels, 0, False)
    if not accepted:
        return
    chosen = found[labels.index(text)]
    if not chosen.fits:
        QMessageBox.warning(window, tr(TITLE), "\n".join(chosen.problems))
        return
    ours, title = game.m_files.root(chosen.guid), chosen.title or chosen.guid

    def swap(doc) -> None:
        count = goalmeter.replace(doc, instances, chosen.guid, ours)
        window.statusBar().showMessage(tr("ui.replace_done", n=count, title=title))

    window._edit(swap, window.doc)  # a refusal (the file would hold itself) is told by the window as for any edit
