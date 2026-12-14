"""The state of a played dialog's input widgets: scroll boxes, sliders and combo boxes, one record per widget.

Start at ``CControls(root)``. The rules are in ``scroll2070``, ``sliders2070`` and ``combos2070``; this holds their
state and finds the widget an input reaches along a chain of ancestors (docs/ui/old-gui-engine.md, "O6: what is
built").
"""

from __future__ import annotations

from . import sliders2070
from .combos2070 import CCombo
from .placing import SNode
from .scroll2070 import CScroll, is_scrolling


def nearest(chain: list[SNode], kind: str) -> SNode | None:
    """The first widget of a kind in a chain of a widget and its ancestors."""
    return next((node for node in chain if node.kind == kind), None)


class CControls:
    """Scroll boxes, sliders (their values) and combo boxes of one tree."""

    def __init__(self, root: SNode) -> None:
        nodes = list(root.walk())
        self.m_scrolls = {node: CScroll(node) for node in nodes if is_scrolling(node)}
        self.m_sliders = {node: sliders2070.initial(node) for node in nodes if node.kind == "SLIDER"}
        self.m_combos = {node: CCombo() for node in nodes if node.kind == "COMBOBOX"}

    def shifts(self) -> dict[SNode, tuple[float, float]]:
        """Every child a scrolled box moves, for ``CMotion.apply``."""
        return {child: move for scroll in self.m_scrolls.values() for child, move in scroll.shifts().items()}

    def scroll(self, chain: list[SNode], notches: float, is_horizontal: bool = False) -> bool:
        """The wheel over a widget: the nearest scroll box above it that can move along the axis takes it."""
        bar = "horz" if is_horizontal else "vert"
        for node in chain:
            scroll = self.m_scrolls.get(node)
            if scroll is not None and scroll.can_scroll(bar):
                scroll.wheel(notches, bar)
                return True
        return False

    def open_combo(self) -> SNode | None:
        """The combo box whose list is open."""
        return next((node for node, combo in self.m_combos.items() if combo.m_is_open), None)
