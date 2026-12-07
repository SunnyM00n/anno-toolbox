"""Combo boxes of 2070's interface played: the open list, its rows, and the selection.

Start at ``CCombo(items)``. A dialog holds no entries: the code that owns the widget fills it (``AddEntry``; the
options page, docs/ui/2070/options.md), so a played dialog takes them from its caller. The list's size and place are not
read: rows are [I] the box's own height, one under the other below it (docs/ui/old-gui-engine.md, "O6: what is built").
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .placing import SNode


def row_rect(node: SNode, row: int) -> tuple[float, float, float, float]:
    """Where a row of an open list stands [I]."""
    x, y, width, height = node.rect
    return x, y + height * (row + 1), width, height


@dataclass
class CCombo:
    """One combo box's entries, its selection (-1 for none) and whether its list is open."""

    m_items: list[str] = field(default_factory=list)
    m_selected: int = -1
    m_is_open: bool = False

    def toggle(self) -> None:
        """A click on the box opens the list or closes it; a list without entries stays shut."""
        self.m_is_open = not self.m_is_open and bool(self.m_items)

    def row_at(self, node: SNode, x: float, y: float) -> int | None:
        """The row of the open list under a point."""
        if not self.m_is_open:
            return None
        for row in range(len(self.m_items)):
            left, top, width, height = row_rect(node, row)
            if left <= x < left + width and top <= y < top + height:
                return row
        return None

    def select(self, row: int) -> bool:
        """Take a row and close the list; True when the selection changed (``SelectionChanged``)."""
        self.m_is_open = False
        if not 0 <= row < len(self.m_items) or row == self.m_selected:
            return False
        self.m_selected = row
        return True

    def step(self, direction: int) -> bool:
        """The arrow keys: the next (previous) entry, not past either end [I]."""
        return self.select(max(0, min(len(self.m_items) - 1, self.m_selected + direction))) if self.m_items else False
