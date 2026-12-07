"""``ScrollRequest`` and ``ScrollGroup``: a widget asks the scroll panel around it to bring it into view
(``RequestScrolling``), and a ``ScrollGroup`` marks the content that scrolls (components.md "ScrollRequest"). The
panel is the nearest ancestor that is one. The game puts the position at the widget's centre as a fraction of the
content, times what the content overflows, corrected towards the widget's edge so that the first item scrolls to 0
and the last to the end: here ``(centre - w/2) / (content - w) x overflow`` [I: the correction is the one that does
that]. An axis the panel does not scroll keeps its value. Nothing is drawn at rest.
"""

from __future__ import annotations

from ...uicore.matrices import bounds
from .. import scrollpanel

REQUEST = 0x7A767934
GROUP, GUID = "ec808b7a", "1d1cd2f3"


def offset_for(state: scrollpanel.SPanelScroll, widget) -> float | None:
    """The content offset (in the panel's units) that brings the placed ``widget`` (a hit) into view, None where the
    content does not overflow."""
    box = bounds(state.content.matrix, *state.content.size)
    start, end = state.axis, state.axis + 2
    content_px = box[end] - box[start]
    mine = bounds(widget.matrix, *widget.size)
    size, centre = mine[end] - mine[start], (mine[start] + mine[end]) / 2 - box[start]
    if state.limit <= 0 or content_px <= size:
        return None
    return min(max((centre - size / 2) / (content_px - size), 0.0), 1.0) * state.limit


def reveal(frame, panel, widget, is_marked) -> tuple | None:
    """The Play value (trail, path, position) that scrolls ``panel`` to show ``widget``, None where nothing moves."""
    state = scrollpanel.read(frame, panel, is_marked)
    offset = offset_for(state, widget) if state is not None else None
    if state is None or offset is None or abs(offset - state.offset) < 1e-6:
        return None
    return scrollpanel.moved(state, offset)
