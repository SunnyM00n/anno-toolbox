"""``ListAnimation``: a staggered start for the items of a list (components.md "ListAnimation"). Each item carries its
own component. On its ``StartCountdown`` it takes a delay of ``d`` x ``IntervalInMS``, with ``d`` its distance in items
from ``StartIndex`` (forwards, backwards or the nearer way by ``Direction``, in groups of ``GroupItemCount`` that
start together); when the delay has passed it fires ``CountdownFinished`` and, for the last item to start,
``LastElementFinished``. ``StopCountdown`` ends the countdown without an event. The files' bindings on the events start
the item's own animations. The game counts the delay down in whole milliseconds per frame; the preview counts exact
seconds.
"""

from __future__ import annotations

from .interaction import value

GUID = "6af13dbf"
INTERVAL, START, STOP, FINISHED, LAST = 0x7A42C444, 0x7FAF18FA, 0x78321D64, 0x7FEDE2B0, 0x775B23DB
START_INDEX, DIRECTION, GROUP = 0x71613087, 0x7C914CC0, 0x711EF887
FORWARD, BACKWARD, BOTH = 0x5A5FF7A0, 0x51410B1B, 0x5377C965  # halo.ListElementDirection


def steps(index: int, count: int, first: int, direction) -> tuple[int, bool]:
    """(the items before this one in the start order, whether this is the last to start) for item ``index`` of
    ``count``, counted from ``first``."""
    if count <= 0:
        return 0, False
    first = min(max(first, 0), count - 1)
    forward, backward = (index - first + count) % count, (first - index + count) % count
    if direction == FORWARD:
        return forward, forward == count - 1
    if direction == BACKWARD:
        return backward, backward == count - 1
    if direction == BOTH:
        nearest = min(forward, backward)
        return nearest, nearest == count // 2 and (count % 2 == 0 or backward < forward)
    return 0, False


def delay(hit, uid: int, index: int, count: int) -> tuple[float, bool]:
    """(the seconds from ``StartCountdown`` to ``CountdownFinished``, whether the item is the last) of item ``index``
    of ``count``."""
    before, is_last = steps(index, count, int(value(hit, uid, START_INDEX, 0) or 0), value(hit, uid, DIRECTION))
    if before > 0:
        before //= max(int(value(hit, uid, GROUP, 1) or 1), 1)
    return before * max(0.0, float(value(hit, uid, INTERVAL, 0) or 0)) / 1000.0, is_last
