"""The Contract dock of the UI editor's window (Qt): what the open scene's shipped original asks of it (the fields it
writes, reads and lists it shows) and how much of it the open scene carries, a section each with its refusals and its
unused reads (``uiengine.contractrows``).

``install(window)`` makes the view, ``show(window)`` fills it for the open scene (only while the dock is open, and again
only when the scene changed). The contract itself comes from an extension at ``features.UI_CONTRACT``; without one the
dock says so. docs/apps/ui-editor.md, "The Contract dock".
"""

from __future__ import annotations

from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QTabWidget, QTreeWidget, QTreeWidgetItem

from ..infra.i18n import N_, tr
from ..suite.apps import features
from ..uiengine import contractrows
from ..uiengine.contractrows import SContractRow
from . import goalview
from .goalview import CGoalView

HELD_TEXT = {True: N_("ui.contract_held"), False: N_("ui.contract_not_held")}
COLORS = {contractrows.REFUSAL: "#c0504d", contractrows.UNUSED: "#b8860b", contractrows.HELD: "#4f9d69"}


class CContractView(QTreeWidget):
    """The sections as top-level rows with their counts, the lines below."""

    def __init__(self) -> None:
        super().__init__()
        self.setAccessibleName(tr("ui.a11y_contract"))
        self.setHeaderHidden(True)
        self.setRootIsDecorated(True)
        self.m_stamp: tuple | None = None

    def show_rows(self, rows: list[SContractRow], held_text: str) -> None:
        """Draw ``rows``; ``held_text`` is the first row's line (whether the scene carries the whole contract)."""
        self.clear()
        head = QTreeWidgetItem([held_text])
        self.addTopLevelItem(head)
        parents: dict[str, QTreeWidgetItem] = {}
        for row in rows:
            if row.is_summary:
                count = row.total if row.section == contractrows.WAITS else f"{row.covered}/{row.total}"
                text = f"{tr(contractrows.SECTIONS[row.section])}: {count}"
                parent = QTreeWidgetItem([text])
                parent.setForeground(0, QBrush(QColor(COLORS[row.level])))
                self.addTopLevelItem(parent)
                parents[row.section] = parent
        for row in rows:
            if not row.is_summary and row.section in parents:
                child = QTreeWidgetItem([row.text])
                child.setForeground(0, QBrush(QColor(COLORS[row.level])))
                child.setToolTip(0, tr(contractrows.LEVELS[row.level]))
                parents[row.section].addChild(child)
        for parent in parents.values():
            parent.setExpanded(parent.childCount() > 0)

    def say(self, text: str) -> None:
        """No rows: the line that says why."""
        self.clear()
        self.addTopLevelItem(QTreeWidgetItem([text]))


def install(window) -> None:
    window.contract, window.goal = CContractView(), CGoalView()
    window.contract_tabs = QTabWidget()
    window.contract_tabs.addTab(window.contract, tr("ui.contract"))
    window.contract_tabs.addTab(window.goal, tr("ui.goal_tab"))
    window.goal.replace_asked.connect(lambda guid: goalview.replace(window, guid))
    window.goal.whole_changed.connect(lambda: goalview.show(window))


def provider(window):
    """The extension that reads the contract of this game's scenes (None: there is none)."""
    return next(
        (spec for spec in features.extensions(features.UI_CONTRACT).values() if window.m_source.key in spec.kinds), None
    )


def show(window) -> None:
    """Fill the Contract tab and the goal tab for the open file (each only while the dock is open)."""
    _show_contract(window)
    goalview.show(window)


def _show_contract(window) -> None:
    """Fill the dock for the open scene: skipped while it is closed, and when the scene has not changed since."""
    dock = window.docks.get("Contract")
    if dock is None or not dock.isVisible():
        return
    view, doc, game = window.contract, window.doc, window.game
    spec = provider(window)
    if doc is None or game is None:
        return
    if spec is None:
        view.say(tr("ui.contract_none"))
        return
    entry = game.m_files.m_entries.get(doc.m_key)
    if entry is None or not entry.is_scene:
        view.say(tr("ui.contract_not_scene"))
        view.m_stamp = None
        return
    stamp = (doc.m_key, doc.m_undo.version())
    if stamp == view.m_stamp:
        return
    try:
        found = spec.coverage(game.m_files, doc.m_key, doc.to_bytes())
    except (KeyError, OSError, ValueError) as error:
        view.say(tr("ui.contract_unread", error=error))
        view.m_stamp = None
        return
    view.m_stamp = stamp
    rows = contractrows.rows_of(found)
    view.show_rows(rows, tr(HELD_TEXT[contractrows.is_held(rows)]))
