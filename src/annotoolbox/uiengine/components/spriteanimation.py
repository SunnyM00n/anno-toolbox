"""``SpriteAnimation``: a frame-by-frame animation over a sprite sheet on a picture (components.md
"SpriteAnimation"). The sheet is ``Columns`` x ``Rows`` equal cells, numbered along the rows. The animation drives the
picture's ``UVScale`` (one cell) and ``UVOffset`` (the cell's centre from the sheet's, in the units the offset uses),
runs from ``StartAtSprite`` to ``EndAtSprite`` (backwards with ``PlayBackward``) at ``FrameRate`` frames a second and
stops after ``LoopCount`` loops (-1 for ever; 0 plays once like 1), staying on its last frame with ``Completed``.
At rest it stands at its first frame. The width and height the offset is taken over are the placed widget's [I].
"""

from __future__ import annotations

from ...formats import phoenixedit
from .interaction import is_true, value

GUID = "47602a46"
ROWS, COLUMNS, RATE, START_AT, END_AT = 0x7345F2F7, 0x731BA6B5, 0x75456F51, 0x705EE8D5, 0x7B1A4933
BACKWARD, LOOPS, AUTO_START, CURRENT = 0x7E15EFCD, 0x7457D7C0, 0x7576EB44, 0x75568FAE
START, STOP, PAUSE, RESUME = 0x727AE463, 0x703CBB25, 0x7800D8B0, 0x790FE186
STARTED, STOPPED, LOOPED, COMPLETED = 0x73F22A76, 0x7EBC4477, 0x7545EA85, 0x7239A771
UV_SCALE, UV_OFFSET, SCALE = (phoenixedit.BUILTIN[name] for name in ("UVScale", "UVOffset", "Scale"))


def _count(hit, uid: int, property_id: int) -> int:
    return int(value(hit, uid, property_id, 0) or 0)


def sprites(hit, uid: int) -> list[int]:
    """The sprites in the order they play (cut at the sheet's last, reversed for ``PlayBackward``); none where the
    sheet or the range is empty, which is where ``Start`` does nothing."""
    columns, rows, end = _count(hit, uid, COLUMNS), _count(hit, uid, ROWS), _count(hit, uid, END_AT)
    first = _count(hit, uid, START_AT)
    if columns == 0 or rows == 0 or end == 0 or end < first:
        return []
    found = list(range(first, min(end, columns * rows - 1) + 1))
    return found[::-1] if is_true(hit, uid, BACKWARD, False) else found


def rest(hit, uid: int) -> int:
    """The sprite shown before it starts: the last of the range for ``PlayBackward``, else ``StartAtSprite``."""
    found = sprites(hit, uid)
    return found[0] if found else _count(hit, uid, START_AT)


def at(hit, uid: int, seconds: float) -> tuple[int, bool]:
    """(the sprite shown, whether every loop is done) ``seconds`` after ``Start``."""
    found, rate, loops = sprites(hit, uid), _count(hit, uid, RATE), _count(hit, uid, LOOPS)
    if not found:
        return rest(hit, uid), False
    step = 1_000_000 // rate if rate > 0 else 0  # the game does not guard a rate of 0
    played = int(max(0.0, seconds) * 1e6 + 1e-3) // step if step else 0
    if loops >= 0 and played >= max(loops, 1) * len(found):  # a negative count is never 0 or 1 when a loop ends
        return found[-1], True
    return found[played % len(found)], False


def cut(hit, uid: int, sprite: int) -> tuple[tuple[float, float], tuple[float, float]]:
    """(``UVScale``, ``UVOffset``) that show ``sprite``."""
    columns, rows = max(1, _count(hit, uid, COLUMNS)), max(1, _count(hit, uid, ROWS))
    scale = (*hit.values.get((SCALE,), (1.0, 1.0)), 1.0)[:2]
    across, down = hit.size[0] / (columns * (scale[0] or 1.0)), hit.size[1] / (rows * (scale[1] or 1.0))
    centre = ((sprite % columns - (columns - 1) / 2) * across, (sprite // columns - (rows - 1) / 2) * down)
    return (1.0 / columns, 1.0 / rows), centre
