"""The old page's element tree: the open dialog's widgets as the shared tree (``uiedit.doctree`` over ``COldDocument``),
kept in step with the stage's pick (Qt).

``install(page)`` wires the page's ``m_elements``; ``fill(page, path)`` shows a dialog's widgets; ``select(page, node)``
marks the row of a widget picked on the stage; a row picked in the tree is the page's ``inspect`` of that widget. The
id of a widget is the document's (``docfacade``). docs/ui/source-layers.md, package 7.
"""

from __future__ import annotations

from PySide6.QtWidgets import QTreeWidgetItemIterator

from ..uiedit import doctree


def ids_of(root) -> list[tuple[object, str]]:
    """Every placed widget under ``root`` with the document's id of it: its ``UNIQUEID``, else the PATHIDs from the
    dialog down to it (``COldDocument.tree``)."""
    found: list[tuple[object, str]] = []

    def visit(node, parents: tuple[str, ...]) -> None:
        widget = node.widget
        found.append((node, str(widget.uid) if widget.uid else "/".join((*parents, widget.path_id))))
        for child in node.children:
            visit(child, (*parents, widget.path_id))

    visit(root, ())
    return found


def install(page) -> None:
    """A row picked in the tree selects its widget on the stage."""
    page.m_elements.currentItemChanged.connect(lambda item, _old: _picked(page, doctree.node_of(item)))


def fill(page, path: str) -> None:
    """Show the dialog ``path``'s widgets in the tree (it holds no rows while no dialog is shown)."""
    page.m_elements.blockSignals(True)
    doctree.fill_tree(page.m_elements, page.document(path).tree() if path else None)
    page.m_elements.blockSignals(False)


def select(page, node) -> None:
    """Mark the row of the widget ``node`` (a scene node picked on the stage); no row for one the tree lacks."""
    pairs = ids_of(page.m_root) if page.m_root is not None and node is not None else []
    wanted = next((ident for placed, ident in pairs if placed is node), None)
    page.m_elements.blockSignals(True)
    items = QTreeWidgetItemIterator(page.m_elements)
    while items.value() is not None:
        item = items.value()
        row = doctree.node_of(item)
        if wanted is not None and row is not None and row.id == wanted:
            page.m_elements.setCurrentItem(item)
            break
        items += 1
    page.m_elements.blockSignals(False)


def _picked(page, row) -> None:
    """The widget a tree row stands for is the stage's pick; a row no placed widget answers to changes nothing."""
    if row is None or page.m_root is None:
        return
    node = next((placed for placed, ident in ids_of(page.m_root) if ident == row.id), None)
    if node is not None:
        page.inspect(node, is_from_tree=True)
