"""Scroll boxes of 2070's interface played: what the wheel and a bar's thumb do to the content of a ``SCROLLBOX``.

Start at ``CScroll(node)``: ``wheel`` moves the content, ``shifts`` says how far each child is moved for the painter. A
box clips to its client area and shows its bars by ``SCROLLBAR_VERT`` / ``SCROLLBAR_HORZ`` (0 never, 1 always, 2 when
needed) [F]; the bars' own size and place are not read, so no bar is drawn and none is dragged
(docs/ui/old-gui-engine.md, "O6: what is built").
"""

from __future__ import annotations

from ..sources.assetdb import decimal
from . import placing
from .placing import SNode

NEVER, ALWAYS, WHEN_NEEDED = 0, 1, 2
WHEEL_NOTCH = 120.0  # one notch of a wheel as the system reports it
FALLBACK_STEP = 20.0  # [I] a notch's pixels when the box names no ``SCROLLBAR_*_STEP_SIZE``
AXES = {"vert": 1, "horz": 0}  # the bar's name -> its index in a size (width, height) and in ``m_offset``


def bar_mode(node: SNode, bar: str) -> int:
    return int(decimal(node.props.get(f"SCROLLBAR_{bar.upper()}"), WHEN_NEEDED))


def step_of(node: SNode, bar: str) -> float:
    """The pixels one wheel notch moves a bar; the horizontal property is the vertical one's twin [I]."""
    found = decimal(node.props.get(f"SCROLLBAR_{bar.upper()}_STEP_SIZE"), 0.0)
    return found if found > 0 else FALLBACK_STEP


class CScroll:
    """One scroll box: its content's size from the children as designed, and how far it is scrolled."""

    def __init__(self, node: SNode) -> None:
        self.m_node = node
        x, y, width, height = placing.client(node)
        self.m_view = (width, height)
        right = max((child.rect[0] + child.rect[2] for child in node.children), default=x)
        bottom = max((child.rect[1] + child.rect[3] for child in node.children), default=y)
        self.m_content = (max(width, right - x), max(height, bottom - y))
        self.m_offset = [0.0, 0.0]  # [horizontal, vertical]

    def reach(self, bar: str) -> float:
        """How far the content can move along a bar's axis."""
        axis = AXES[bar]
        return max(0.0, self.m_content[axis] - self.m_view[axis])

    def is_shown(self, bar: str) -> bool:
        """Whether a bar shows: 1 always, 2 when the content is longer than the view, 0 never [F]."""
        mode = bar_mode(self.m_node, bar)
        return mode == ALWAYS or (mode == WHEN_NEEDED and self.reach(bar) > 0)

    def can_scroll(self, bar: str) -> bool:
        """Whether the user can move the content along a bar [I: a bar that never shows leaves it to code]."""
        return bar_mode(self.m_node, bar) != NEVER and self.reach(bar) > 0

    def _set(self, bar: str, value: float) -> bool:
        axis = AXES[bar]
        found = max(0.0, min(self.reach(bar), value))
        moved = found != self.m_offset[axis]
        self.m_offset[axis] = found
        return moved

    def wheel(self, notches: float, bar: str = "vert") -> bool:
        """The wheel turned ``notches`` (positive: away from the user, which moves the content down [I]); True when the
        content moved."""
        if not self.can_scroll(bar):
            return False
        return self._set(bar, self.m_offset[AXES[bar]] - notches * step_of(self.m_node, bar))

    def shifts(self) -> dict[SNode, tuple[float, float]]:
        """How far each child, with its subtree, is moved from where it was designed."""
        move = (-self.m_offset[0], -self.m_offset[1])
        return dict.fromkeys(self.m_node.children, move) if move != (0.0, 0.0) else {}
