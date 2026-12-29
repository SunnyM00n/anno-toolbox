"""The UI editor's Build tab (Qt): the build rules (``uiengine.buildrules``) run on the open file after each edit, off the
window's thread, the findings listed with the fix of each, and the save refused for a refusal the edit brought.

``findings(doc)`` and ``introduced(doc)`` are the Qt-free part; ``apply_fix(doc, finding)`` is one undo step;
``CBuildChecks`` is the tab's widget (``window.build_checks``, made by ``install``). docs/apps/ui-editor.md,
"Build rules".
"""

from __future__ import annotations

import weakref

import shiboken6
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from ..formats import phoenixedit, phoenixread
from ..infra.i18n import N_, tr, trn
from ..suite.background import CBackground
from ..uiengine import buildrules, uidoc

TITLE = N_("ui.build_checks")
ROLE = Qt.ItemDataRole.UserRole
type _Opened = tuple[int, frozenset[tuple[int, str, str]]]
_g_kept: weakref.WeakKeyDictionary[uidoc.CUiDoc, _Opened] = weakref.WeakKeyDictionary()
_g_last: weakref.WeakKeyDictionary[uidoc.CUiDoc, tuple[int, list[buildrules.SBuildFinding]]] = (
    weakref.WeakKeyDictionary()
)


def _components(doc: uidoc.CUiDoc) -> frozenset[int] | None:
    """The component ids of the game's files (B7), None where the file's files cannot say."""
    source = getattr(doc.m_files, "game_components", None)
    return source() if source is not None else None


def _opened(doc: uidoc.CUiDoc) -> _Opened:
    """What the file had when it was opened, found once per document: its own ``ValueChange`` bindings (a shipped file
    edited in place keeps its own) and the keys of its findings."""
    if doc not in _g_kept:
        opened = phoenixread.load(doc.m_original, doc.m_schema).m_root
        kept = phoenixedit.count_converter(opened, phoenixedit.VALUE_CHANGE)
        rows = buildrules.check_root(doc.m_key, opened, kept_value_changes=kept, game_components=_components(doc))
        _g_kept[doc] = kept, frozenset(row.key for row in rows)
    return _g_kept[doc]


def findings(doc: uidoc.CUiDoc) -> list[buildrules.SBuildFinding]:
    """The build rules over the open file as it is now; the last result stands while no edit changed the file."""
    last = _g_last.get(doc)
    if last is not None and last[0] == doc.m_generation:
        return last[1]
    generation = doc.m_generation
    rows = buildrules.check_root(
        doc.m_key, doc.m_root, kept_value_changes=_opened(doc)[0], game_components=_components(doc)
    )
    _g_last[doc] = generation, rows
    return rows


def apply_fix(doc: uidoc.CUiDoc, finding: buildrules.SBuildFinding) -> bool:
    """Apply the fix of ``finding`` to ``doc`` as one undo step; False where the finding has none."""
    if finding.fix is None:
        return False
    fix = finding.fix
    doc.change(fix.label, list(phoenixedit.walk(doc.m_root)), lambda: fix.apply(doc.m_root))
    return True


def introduced(doc: uidoc.CUiDoc) -> list[buildrules.SBuildFinding]:
    """The refusals of the file now that it did not have when it was opened: what an edit of this session broke (a
    shipped file's own faults, or those of an older Toolbox's file, never refuse a save)."""
    before = _opened(doc)[1]
    return [row for row in findings(doc) if row.is_refusal and row.key not in before]


def message_of(finding: buildrules.SBuildFinding) -> str:
    """The finding in plain words: its rule, what is wrong and what would happen."""
    return f"{finding.tag}: {finding.message}"


class CBuildChecks(QWidget):
    """The tab's widget over the UI window ``window``: the findings, the fix of the picked one, the count."""

    counted = Signal()  # the findings were listed anew (the Problems dock counts them in its title)

    def __init__(self, window) -> None:
        super().__init__()
        self.m_window = window
        self.m_findings: list[buildrules.SBuildFinding] = []
        self.m_listed: tuple[uidoc.CUiDoc, int] | None = None  # the file and generation the list shows
        self._m_is_running, self._m_should_run_again = False, False
        self._m_background = CBackground(self)
        self.m_state = QLabel(tr("ui.build_checks_clean"))
        self.m_list = QTreeWidget()
        self.m_list.setHeaderLabels(
            [tr("ui.build_checks_rule"), tr("ui.build_checks_finding"), tr("ui.build_checks_fix")]
        )
        self.m_list.currentItemChanged.connect(lambda item, _old: self._picked(item))
        self.m_apply = QPushButton(tr("ui.build_checks_apply"))
        self.m_apply.setEnabled(False)
        self.m_apply.clicked.connect(self.apply_picked)
        row = QHBoxLayout()
        row.addWidget(self.m_apply)
        row.addWidget(self.m_state)
        row.addStretch(1)
        lay = QVBoxLayout(self)
        lay.addLayout(row)
        lay.addWidget(self.m_list)

    def refresh(self) -> None:
        """Check the open file off the window's thread; one run at a time, a run asked for meanwhile follows it."""
        window = self.m_window
        doc = window.doc
        if doc is None:
            self.m_listed = None
            self._set([])
            return
        play = getattr(window, "play", None)
        if play is not None and play.m_active:  # a hover places the file again: the rules depend on the file only
            return
        if self._m_is_running:
            self._m_should_run_again = True
            return
        if self.m_listed is not None and self.m_listed[0] is doc and self.m_listed[1] == doc.m_generation:
            return  # what is listed is the file as it is
        self._m_is_running, self._m_should_run_again = True, False

        def work():
            generation = doc.m_generation
            return doc, generation, findings(doc)

        window._when_idle(lambda: self._m_background.run(work, self._done, window.m_is_layout_synchronous))

    def _done(self, result) -> None:
        if not shiboken6.isValid(self):
            return
        self._m_is_running = False
        if isinstance(result, Exception):
            self.m_state.setText(tr("ui.build_checks_failed", error=result))
        else:
            doc, generation, rows = result
            if doc is self.m_window.doc and generation == doc.m_generation:  # an edit meanwhile: the rows are stale
                self.m_listed = doc, generation
                self._set(rows)
            else:
                self._m_should_run_again = True
        if self._m_should_run_again:
            self.refresh()

    def _set(self, rows: list[buildrules.SBuildFinding]) -> None:
        self.m_findings = rows
        self.m_list.clear()
        for found in rows:
            item = QTreeWidgetItem([found.tag, found.message, found.fix.label if found.fix else ""])
            item.setToolTip(1, tr("ui.build_checks_would_fail"))
            item.setData(0, ROLE, found)
            self.m_list.addTopLevelItem(item)
        self.m_list.resizeColumnToContents(0)
        self.m_state.setText(trn("ui.build_checks_n", len(rows)) if rows else tr("ui.build_checks_clean"))
        self.m_apply.setEnabled(False)
        self.counted.emit()

    def _picked(self, item: QTreeWidgetItem | None) -> None:
        found = item.data(0, ROLE) if item is not None else None
        self.m_apply.setEnabled(found is not None and found.fix is not None)
        self.m_apply.setToolTip("" if found is None or found.fix is not None else tr("ui.build_checks_no_fix"))

    def picked(self) -> buildrules.SBuildFinding | None:
        """The finding picked in the list, None where none is."""
        item = self.m_list.currentItem()
        return item.data(0, ROLE) if item is not None else None

    def apply_picked(self) -> None:
        """Apply the fix of the picked finding as one undo step (Ctrl+.); the file is checked again by the edit. With
        none picked nothing is changed: the dock opens on the first finding that has a fix, to select it."""
        found = self.picked()
        if found is None:
            for number, row in enumerate(self.m_findings):
                item = self.m_list.topLevelItem(number)
                if row.fix is not None and item is not None:
                    self.m_list.setCurrentItem(item)
                    dock = self.m_window.docks["Problems"]
                    dock.show()
                    dock.raise_()
                    break
            return
        if found.fix is None:
            return
        self.m_window._edit_open(lambda doc: apply_fix(doc, found))


def install(window) -> CBuildChecks:
    """The window's tab widget (``window.build_checks``); ``uidocks.build`` puts it into the Problems dock."""
    window.build_checks = CBuildChecks(window)
    return window.build_checks
