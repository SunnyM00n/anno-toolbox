"""The ``TextSizing`` component: it reports a text sizing factor. On a label that is the label's own factor (its
built-in ``TextSizingFactor``, a run-time value a binding writes), else the scene's: the context's ``m_text_sizing``
(1 without a scene client, as in every dump; the option that sets it is not in plain code). On any other widget it is
the scene's [E, 2026-12-06]. ``labels.text_style`` scales a label's font size by the same factor. Start at ``KIND``.
"""

from __future__ import annotations

from ...formats import phoenixedit
from .. import elements
from .core import SComponentKind, SComponentView

TEXT_SIZING_GUID = "d7973902"
TEXT_SIZING_FACTOR = 0x7A677A36
OWN_FACTOR = phoenixedit.BUILTIN["TextSizingFactor"]  # the label's own


def own(written) -> float | None:
    """A label's own factor as a binding wrote it; None for anything that is not a usable factor."""
    usable = isinstance(written, (int, float)) and not isinstance(written, bool) and written > 0
    return float(written) if usable else None


def factor(view: SComponentView) -> float:
    """The label's own factor, else the scene's."""
    if elements.kind_of(view.node) == "label":
        found = own(view.scope.m_writes.get(view.target, {}).get((OWN_FACTOR,)))
        if found is not None:
            return found
    return float(view.scope.m_ctx.m_text_sizing)


KIND = SComponentKind(TEXT_SIZING_GUID, {TEXT_SIZING_FACTOR: factor})
