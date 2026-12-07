"""2070's tooltips: which text a widget shows, when it shows and hides, and where it stands.

Start at ``CTooltipTimer`` (the delays), ``text_of`` (the widget's text in its state) and ``place`` (the five
alignments). The delays and placements are the game's own [E]; the text keys are ``gui2070.TOOLTIP_TEXT_OFFSET``
(docs/ui/old-gui-engine.md §1.8).
"""

from __future__ import annotations

from collections.abc import Callable

from ..uicore.matrices import Rect
from .gui2070 import tooltip_text_id

SHOW_MS, HIDE_MS = 500.0, 200.0
ABOVE, BELOW, LEFT, RIGHT, MOUSE = "0", "1", "2", "3", "4"  # ``TOOLTIP.ALIGNMENT``


def _guid(props: dict, key: str) -> int:
    group = props.get(key)
    value = str(group.get("TEXT", "")).strip() if isinstance(group, dict) else ""
    return int(value) if value.isdigit() else 0


def text_of(
    text: Callable[[int], str], props: dict, is_disabled: bool = False, is_toggled: bool = False
) -> str:  # fmt: skip
    """The tooltip a widget shows: the disabled one when it is disabled (nothing without one), the pressed one when it
    is toggled on, else the normal one; "" without a text. ``text`` reads a text id (``COldGui.text``)."""
    if is_disabled:
        key = "TOOLTIP_DISABLED"
    else:
        key = "TOOLTIP_PRESSED" if is_toggled and _guid(props, "TOOLTIP_PRESSED") else "TOOLTIP"
    guid = _guid(props, key)
    if not guid:
        return ""
    ident = tooltip_text_id(key, guid)
    found = text(ident)
    return "" if found == f"#{ident}" else found


def alignment_of(props: dict) -> str:
    group = props.get("TOOLTIP")
    return str(group.get("ALIGNMENT", ABOVE)).strip() if isinstance(group, dict) else ABOVE


def anchor_of(props: dict) -> tuple[str, str]:
    """(``ANCHORWINDOW``, a window id; ``REFWINDOW``, a window's name): "" where none."""
    group = props.get("TOOLTIP")
    group = group if isinstance(group, dict) else {}
    return str(group.get("ANCHORWINDOW") or "").strip(), str(group.get("REFWINDOW") or "").strip()


def place(
    alignment: str, anchor: Rect, size: tuple[float, float], mouse: tuple[float, float], screen: tuple[float, float]
) -> tuple[float, float]:  # fmt: skip
    """Where a tooltip of ``size`` stands: above the anchor when it fits (0), below (1), to the right (3), to the left
    (2) or at the mouse (4); one that does not fit goes to the left or to the anchor's left edge; always on the screen.
    [I] Which edge the other axis lines up with: the anchor's left or top."""
    x, y, width, height = anchor
    wide, high = size
    spots = {
        ABOVE: (x, y - high),
        BELOW: (x, y + height),
        RIGHT: (x + width, y),
        LEFT: (x - wide, y),
        MOUSE: mouse,
    }

    def fits(spot: tuple[float, float]) -> bool:
        return spot[0] >= 0 and spot[1] >= 0 and spot[0] + wide <= screen[0] and spot[1] + high <= screen[1]

    wanted = spots.get(alignment, spots[ABOVE])
    if not fits(wanted) and alignment != MOUSE:
        wanted = spots[LEFT] if x - wide >= 0 else (x, wanted[1])
    return (
        max(0.0, min(wanted[0], screen[0] - wide)),
        max(0.0, min(wanted[1], screen[1] - high)),
    )


class CTooltipTimer:
    """When the tooltip of the widget under the pointer shows: 500 ms after the hover began, at once while another was
    just showing; it hides 200 ms after the pointer left."""

    def __init__(self) -> None:
        self.m_key: object | None = None  # what the pointer is over, with a tooltip
        self.m_since_ms = 0.0
        self.m_shown: object | None = None
        self.m_left_ms: float | None = None  # when the pointer left what is shown

    def hover(self, key: object | None, now_ms: float) -> None:
        """The pointer is over ``key`` (None: over nothing with a tooltip)."""
        self.shown(now_ms)  # settle what the delays have done by now
        if key == self.m_key:
            return
        self.m_key, self.m_since_ms = key, now_ms
        if self.m_shown is None:
            return
        if key is None:
            self.m_left_ms = now_ms
        else:  # another was showing: this one shows at once
            self.m_shown, self.m_left_ms = key, None

    def shown(self, now_ms: float) -> object | None:
        """What the tooltip shows at ``now_ms``, None for none."""
        if self.m_left_ms is not None and now_ms - self.m_left_ms >= HIDE_MS:
            self.m_shown, self.m_left_ms = None, None
        if self.m_shown is None and self.m_key is not None and now_ms - self.m_since_ms >= SHOW_MS:
            self.m_shown = self.m_key
        return self.m_shown

    def is_waiting(self, now_ms: float) -> bool:
        """Whether a delay is still running."""
        shown = self.shown(now_ms)
        return self.m_left_ms is not None or (shown is None and self.m_key is not None)
