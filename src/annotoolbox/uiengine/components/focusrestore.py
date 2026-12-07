"""``FocusRestore``: where the focus goes back to when its ``RestoreFocus`` event fires (components.md
"FocusRestore"). ``RestoreOuterFocus`` saves the focus that was outside when the focus enters the popup (possibly
none); ``RestoreInnerFocus`` saves the one inside when the focus leaves it. A save made while one is held replaces it
only with ``AllowSavedFocusOverwrite``. On ``RestoreFocus`` with something saved, an outer one acts only while the
focus is inside the popup, an inner one only while it is outside; the saved widget (or no focus) is then restored and
forgotten. Where the focus goes when the saved widget cannot take it is the game's and not run here [I].
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .interaction import below, is_true, value

GUID = "e313a014"
RESTORE, TYPE, OVERWRITE = 0x77108438, 0x7A65B6CB, 0x776ABB93
OUTER, INNER = 0x54DB4FAA, 0x545C7BD6  # halo.FocusRestoreType


@dataclass
class SSaved:
    """The focus saved per popup (its trail): the one the focus came from (``outer``) and the one it left (``inner``);
    a saved ``None`` is "no focus"."""

    outer: dict = field(default_factory=dict)
    inner: dict = field(default_factory=dict)


def _save(held: dict, hit, uid: int, old: tuple | None) -> None:
    if hit.trail not in held or is_true(hit, uid, OVERWRITE, False):
        held[hit.trail] = old


def note(saved: SSaved, popups: list, old: tuple | None, new: tuple | None) -> None:
    """Save what a move of the focus from ``old`` to ``new`` (trails, None: no focus) tells each popup, ``popups`` its
    (hit, uid)."""
    for hit, uid in popups:
        was_in = old is not None and below(old, hit.trail)
        is_in = new is not None and below(new, hit.trail)
        kind = value(hit, uid, TYPE, OUTER)  # a type that is neither saves nothing
        if is_in and not was_in and kind == OUTER:
            _save(saved.outer, hit, uid, old)
        elif was_in and not is_in and kind == INNER:
            _save(saved.inner, hit, uid, old)


def restored(saved: SSaved, hit, uid: int, current: tuple | None) -> tuple[bool, tuple | None]:
    """(whether the popup restores the focus now, the trail it goes to, None for no focus); what was saved is dropped
    once it acted. ``current``: the trail that holds the focus now."""
    kind = value(hit, uid, TYPE, OUTER)
    held = saved.inner if kind == INNER else saved.outer
    is_inside = current is not None and below(current, hit.trail)
    if hit.trail not in held or (kind == OUTER and not is_inside) or (kind == INNER and is_inside):
        return False, None  # any other type acts whenever something is saved (nothing is: ``note``)
    return True, held.pop(hit.trail)
