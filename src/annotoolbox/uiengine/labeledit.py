"""What an edit of a label's text in place writes: the text line its ``LocalizationId`` names, its stored ``Text``, or
nothing, where a binding or the running game gives the text.

``target(ctx, node, values)`` decides it in the order ``labels.label_text`` shows a text (``values``: what the layout
placed the label with); ``line_to_write`` is what a new line means for the project. docs/apps/ui-editor.md, "Editing a
text in place".
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..formats import phoenixfields
from . import elements, uifiles
from .labels import LOCALIZATION_ID, TEXT


class ETextTarget(Enum):
    """Where a label's shown text comes from, and so where an edit of it goes."""

    LINE = "line"  # a text line of the game: the project's line of that id, for the preview's language
    TEXT = "text"  # the label's stored Text: the field of the file that owns the label
    BOUND = "bound"  # a binding or the running game writes it: nothing a mod's file holds


@dataclass(frozen=True)
class STextTarget:
    """``text`` is what the editor starts with, as written (expressions and markup unfilled); ``line`` the line id
    and ``language`` its language for ``ETextTarget.LINE``."""

    kind: ETextTarget
    text: str = ""
    line: int | None = None
    language: str = ""


def target(ctx, node: dict, values: dict | None) -> STextTarget:
    """Where the text a label shows comes from: the game's held text and a binding's text are not edited; a line
    its ``LocalizationId`` names in the preview's language wins over a stored text, as it does when it is shown."""
    values = values or {}
    if elements.held_for(ctx.m_live_text, elements.SElement(node, "label")) is not None:
        return STextTarget(ETextTarget.BOUND)
    loca = values[(LOCALIZATION_ID,)] if (LOCALIZATION_ID,) in values else phoenixfields.get(node, "LocalizationId")
    loca = loca if isinstance(loca, str) else ""
    line = ctx.m_files.text_of(loca, ctx.m_language) if loca else None
    if line:
        return STextTarget(ETextTarget.LINE, line, uifiles.line_id(loca), ctx.m_language)
    if values.get((TEXT,)) is not None:  # a binding wrote it (an empty text too: it keeps the label empty)
        return STextTarget(ETextTarget.BOUND, str(values[(TEXT,)]))
    stored = phoenixfields.get(node, "Text")
    return STextTarget(ETextTarget.TEXT, stored if isinstance(stored, str) else "")


def line_to_write(game_text: str | None, text: str) -> str | None:
    """What the project holds for a line edited to ``text``: the text, or None where it is the game's own again (no
    line of the project then stands over it)."""
    return None if game_text is not None and text == game_text else text
