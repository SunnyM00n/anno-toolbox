"""An infotip as the preview shows it: the game's definition (``infotipdefs``) turned into rows of text, its texts taken
from the game's text tables and the asset the tip names (``AssetData(RefGuid).Text`` is the asset's name,
``GetInfoDescription`` its description).

``card(ctx, request)`` is the entry (``request``: ``components.infotiparea.STipRequest``). An expression that reads the
running game stays as written and is counted in ``SCard.held_back``: no value is made up. The game's per-element
visibility check is not known [I], so every element shows and the conditional ones are counted in ``SCard.unchecked``.
docs/ui/117/tooltips.md "The infotip in the preview".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import infotipdefs, playinput, textmarkup
from .components.infotiparea import STipRequest

ASSET_NAME = re.compile(r"AssetData\((RefGuid|\d+)\)\.Text")
ASSET_DESCRIPTION = re.compile(r"ToolOneHelper:GetInfoDescription\((RefGuid|\d+)\)")
MAX_DEPTH = 12  # templates inside templates: a loop in the data ends here
BALANCING_GUID = 500671  # the ``InfoTipBalancing`` asset
# the row style each element kind draws in; a kind that is not here only holds elements (or draws no text)
STYLES = {
    "Headline": "headline", "HeadlineWithSubline": "headline", "HeadlineItem": "headline", "HeadlineColor": "headline",
    "Subheader": "subheader", "Subline": "subline", "Paragraph": "paragraph", "ParagraphMain": "paragraph",
    "ParagraphFluff": "fluff", "TextValue": "value", "TextValueMain": "value", "Shortcut": "value",
    "SeparatorLine": "line", "SeparatorLineCenter": "line", "SeparatorSpace": "gap",
}  # fmt: skip


@dataclass(frozen=True)
class SRow:
    """One line of a card: its ``style`` (headline, subheader, subline, paragraph, fluff, value, line, gap), its text
    and, for a ``value`` row, the text on the right."""

    style: str
    text: str = ""
    value: str = ""


@dataclass(frozen=True)
class SCard:
    """The rows of a tip, and how many expressions were left as written for want of the running game."""

    rows: tuple[SRow, ...]
    held_back: int = 0
    unchecked: int = 0  # elements with a visibility condition the game may have dropped; the preview shows them
    min_width: float = 0.0  # the ``InfoTipBalancing`` asset's ``InfoTipMinWidth`` (0: the asset is not known)

    def plain(self) -> str:
        """The card as lines of text (a value row as ``text: value``)."""
        lines = [f"{row.text}: {row.value}" if row.value and row.text else row.text or row.value for row in self.rows]
        return "\n".join(line for line in lines if line)


@dataclass(frozen=True)
class SShown:
    """A tip on show: its card and where it hangs (``request``)."""

    card: SCard
    request: STipRequest | None  # None: a tip with no area to hang on (it hangs from the pointer)


def _asset(ctx, token: str, ref: int):
    """The asset an expression names (``RefGuid``: the tip's own), and the game's asset table; None for neither."""
    game = getattr(ctx, "m_game_data", None)
    guid = ref if token == "RefGuid" else int(token)
    return (game.m_assets, guid) if game is not None and guid > 0 else None


def _fill(ctx, text: str, ref: int, counter: list[int]) -> str:
    """``text`` with the expressions the game's data answers filled; the others stay and are counted."""

    def resolve(expression: str, _format: str) -> str | None:
        for pattern, method in ((ASSET_NAME, "name"), (ASSET_DESCRIPTION, "description")):
            found = pattern.fullmatch(expression)
            asset = _asset(ctx, found.group(1), ref) if found else None
            line = getattr(asset[0], method)(asset[1], ctx.m_language) if asset else None
            if line:
                return line
        counter[0] += 1
        return None

    return textmarkup.evaluate(text, resolve)


def _line(ctx, literal: str, text_id: int, ref: int, counter: list[int]) -> str:
    """One text of an element: its literal text, else the game's line of its id, expressions filled, tags dropped."""
    text = literal or (ctx.m_files.texts(ctx.m_language).get(text_id, "") if text_id else "")
    return textmarkup.parse(_fill(ctx, text, ref, counter)).plain.strip() if text else ""


def _rows(ctx, element: infotipdefs.SInfoElement, ref: int, counter: list[int], depth: int) -> list[SRow]:
    if depth > MAX_DEPTH:
        return []
    out: list[SRow] = []
    counter[1] += element.is_conditional
    style = STYLES.get(element.kind)
    if style is not None:
        text = _line(ctx, element.text, element.text_id, ref, counter)
        value = _line(ctx, element.value, element.value_id, ref, counter) if style == "value" else ""
        if text or value or style in ("line", "gap"):  # an element that holds nothing the data gives draws nothing
            out.append(SRow(style, text, value))
        subline = _line(ctx, element.subtext, 0, ref, counter) if element.kind == "HeadlineWithSubline" else ""
        out += [SRow("subline", subline)] if subline else []
    if element.kind == "Template" and element.template:
        known = infotipdefs.definitions(ctx.m_files).get(element.template)
        for part in known.elements if known is not None else ():
            out += _rows(ctx, part, ref, counter, depth + 1)
    for child in element.children:
        out += _rows(ctx, child, ref, counter, depth + 1)
    return out


def min_width(ctx) -> float:
    """``InfoTipMinWidth`` of the ``InfoTipBalancing`` asset (GUID 500671), 0 where the game data has none."""
    game = getattr(ctx, "m_game_data", None)
    found = game.m_assets.values((BALANCING_GUID, ""), "InfoTipMinWidth") if game is not None else []
    try:
        return float(found[0]) if found else 0.0
    except ValueError:
        return 0.0


def card(ctx, request: STipRequest) -> SCard | None:
    """The card of a tip request: its definition's rows; where the game has no such definition, the lines of the text
    and asset it names (``playinput.tip``); None where there is nothing to show."""
    definition = infotipdefs.definitions(ctx.m_files).get(request.definition) if request.definition > 0 else None
    if definition is not None:
        counter = [0, 0]
        rows = [row for element in definition.elements for row in _rows(ctx, element, request.ref, counter, 0)]
        if rows:
            return SCard(tuple(rows), counter[0], counter[1], min_width(ctx))
    lines = [textmarkup.parse(text).plain.strip() for text in playinput.tip(ctx, [request.hit]).split("\n")]
    rows = tuple(SRow("headline" if number == 0 else "paragraph", text) for number, text in enumerate(lines) if text)
    return SCard(rows, min_width=min_width(ctx)) if rows else None
