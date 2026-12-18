"""The element tree and the property rows of any UI source (Qt), drawn from its ``IUiDocument``.

``fill_tree`` shows ``document.tree()`` as the rows of a tree widget (each row keeps its ``SNode``); ``tree_path`` and
``restore_path`` keep the selected row across a refill; ``add_rows`` lists a node's properties as label rows. A page
that edits keeps its own editors for what its source can change beyond a text. docs/ui/source-layers.md, package 7.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFormLayout, QLabel, QTreeWidget, QTreeWidgetItem

from ..uimodel.records import SNode, SProperty

ROLE = Qt.ItemDataRole.UserRole


def fill_tree(tree: QTreeWidget, root: SNode | None) -> None:
    """Show ``root`` and what lies under it as the tree's rows, the first row open and selected; no root clears it."""
    tree.clear()
    if root is None:
        return

    def add(parent: QTreeWidget | QTreeWidgetItem, node: SNode) -> None:
        item = QTreeWidgetItem([node.name])
        item.setData(0, ROLE, node)
        parent.addChild(item) if isinstance(parent, QTreeWidgetItem) else parent.addTopLevelItem(item)
        for child in node.children:
            add(item, child)

    add(tree, root)
    top = tree.topLevelItem(0)
    if top is not None:
        top.setExpanded(True)
        tree.setCurrentItem(top)


def node_of(item: QTreeWidgetItem | None) -> SNode | None:
    """The node a row shows, None for no row."""
    return item.data(0, ROLE) if item is not None else None


def tree_path(tree: QTreeWidget) -> list[int]:
    """The child positions from the top row down to the selected one (empty: none selected)."""
    current, path = tree.currentItem(), []
    while current is not None:
        parent = current.parent()
        path.insert(0, parent.indexOfChild(current) if parent is not None else 0)
        current = parent
    return path


def restore_path(tree: QTreeWidget, path: list[int]) -> None:
    """Select the row ``path`` leads to (its parents open); as far down as the tree still goes."""
    item = tree.topLevelItem(0)
    for row in path[1:]:
        if item is None or row >= item.childCount():
            break
        item.setExpanded(True)
        item = item.child(row)
    if item is not None:
        tree.setCurrentItem(item)


def add_rows(form: QFormLayout, properties: tuple[SProperty, ...], label_of: Callable[[str], str] = str) -> None:
    """One read-out row per property: its label (``label_of`` of the key) and its value as text."""
    for prop in properties:
        form.addRow(
            label_of(prop.key),
            QLabel(str(prop.value), textInteractionFlags=Qt.TextInteractionFlag.TextSelectableByMouse),
        )
