"""The ``TextResolver`` component: ``Result`` is the game's text of the line ``TextGUID`` names, in the language the
preview shows. Start at ``KIND``. docs/ui/117/components.md "Computed components".
"""

from __future__ import annotations

from .core import SComponentKind, SComponentView

TEXT_RESOLVER_GUID = "b5dc670a"
TEXT_GUID, RESULT = 0x76C09519, 0x786165F0  # TextSource (0x7BCD007A) is written and read by no shipped file


def result(view: SComponentView) -> str | None:
    """The line's text as the text file holds it (its expressions stay for the label that shows it); None for an
    empty id or one the game has no line for, which keeps the declared empty text."""
    loca = view.held(TEXT_GUID)
    if not isinstance(loca, str) or not loca:
        return None
    ctx = view.scope.m_ctx
    return ctx.m_files.text_of(loca, ctx.m_language)


KIND = SComponentKind(
    TEXT_RESOLVER_GUID,
    {RESULT: result},
    pending="TextSource: no shipped file writes or reads it, so what it selects is open (Q: TextResolver)",
)
