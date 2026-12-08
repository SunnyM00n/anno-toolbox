"""The measured rules of text: a label's box and where its text starts, what the glyph data leaves out, markup's unknown
tags and the text atoms' property container. Their numbers and switches are ``measured.text``.

Start at ``sized`` and ``text_top``; ``labels``, ``textmetrics``, ``textmarkup`` and ``scope`` read the files and call
these, and ``break_rules`` is what the line breaker takes (docs/ui/117/layout.md "Labels" and "Leading").
"""

from __future__ import annotations

import unicodedata

from ...uicore.linebreak import SOFT_HYPHEN, UNDRAWN, SBreakRules
from ...uicore.textstyle import EAlign, EVerticalAlign, STextStyle, aligned_offset
from . import value

TEXT_PROPERTIES = "5967c1cd-8fbf-40f2-9781-97a231d04f58"  # the template of the text atoms' ``-Properties``
LEADING_FIELD = 0x25EF14E9  # its ``Leading``
NO_TEMPLATE = ""  # a property that names no template: no container is known for it
# what an unset field of a property container holds, where no shipped file declares it: the registry's record
CONTAINER_DEFAULTS: dict[tuple[str, tuple[int, ...]], str] = {(TEXT_PROPERTIES, (LEADING_FIELD,)): "text.atoms_leading"}
# ``AlignmentY`` as the ``EAlign`` that places the same way down the room; the others stay at the start
_DOWN: dict[int, EAlign] = {EVerticalAlign.CENTER: EAlign.CENTER, EVerticalAlign.BOTTOM: EAlign.RIGHT}


def container_default(own_info: dict | None, rest: list[int]):
    """The default of a field (``rest``: the path under the property) of the container an own property holds
    (``own_info``: its ``bindings.property_info``); None where none is known."""
    template = (own_info or {}).get("template") or NO_TEMPLATE
    found = CONTAINER_DEFAULTS.get((template, tuple(rest)))
    return None if found is None else value(found)


def passed_down(template: str | None, stored: dict, written: dict) -> tuple[dict, dict]:
    """What the placing instance stores below a property and what it writes there, as the object takes them: a stored
    field of the text atoms' container (``template``) reaches the atoms like a written one."""
    if template == TEXT_PROPERTIES and value("text.atoms_take_stored"):
        return {}, {**stored, **written}
    return stored, written


def box_origin(style: STextStyle, modes: tuple, shown: tuple[float, float]) -> tuple[float, float]:
    """Where a label's box starts in its plane: on an axis whose box is the shown text's (``sized``) at the place
    the text is aligned to, else at the plane's origin (layout.md "Labels"). A
    baseline alignment needs the font's ascent, which is not known here: such a box stays at the origin."""
    free = (style.plane[0] - shown[0], style.plane[1] - shown[1])
    down = _DOWN.get(style.valign, EAlign.LEFT)
    origin = (aligned_offset(free[0], style.align), aligned_offset(free[1], down))
    texts = (
        sized(axis_mode, plane, axis_shown) == axis_shown and axis_shown != plane
        for axis_mode, plane, axis_shown in zip(modes, style.plane, shown, strict=True)
    )
    if not value("text.box_starts_at_text"):
        return (0.0, 0.0)
    is_text_x, is_text_y = texts
    return (origin[0] if is_text_x else 0.0, origin[1] if is_text_y else 0.0)


def sized(mode, plane: float, shown: float) -> float:
    """One axis of a label's box by its sizing mode (``TextBoxSizing``): 0 the plane, 1 the shown text, 2 the larger,
    3 the smaller (measured: layout.md "Labels")."""
    if not value("text.box_by_sizing_mode"):
        return plane
    return {1: shown, 2: max(plane, shown), 3: min(plane, shown)}.get(int(mode or 0), plane)


def text_top(valign: int, plane: float, height_px: float, ascent: float, first: float, rise: float = 0.0) -> float:
    """Where a text of ``height_px`` starts in a plane of ``plane`` by its ``AlignmentY``: 0 top, 1 centred, 2 the last
    line's baseline on the plane's bottom edge, 3 bottom; ``first`` is the height of the first line (the font's own),
    ``rise`` how far a top-aligned text starts above the plane for a taller picture, all in the label's own units
    (layout.md "The text probe")."""
    if valign == EVerticalAlign.CENTER:
        return (plane - height_px) / 2
    if valign == EVerticalAlign.BASELINE and value("text.baseline_on_plane_bottom"):
        return plane - (height_px - first) - ascent
    return plane - height_px if valign in (EVerticalAlign.BOTTOM, EVerticalAlign.BASELINE) else -rise


def picture_drop(line_height: float, picture_height: float) -> float:
    """How far below its line's top a picture inside a text is drawn: centred on the line."""
    return (line_height - picture_height) / 2 if value("text.picture_centred_counts_whole") else 0.0


def is_drawn_as_space(char: str) -> bool:
    """Whether a character a font has no glyph for takes its space (U+00A0 measured, the other spaces [I])."""
    return unicodedata.category(char) == "Zs" and value("text.missing_space_is_space")


def undrawn() -> frozenset[str]:
    """The characters that take no room: the zero-width marks, and a soft hyphen (a break at one is [I])."""
    return UNDRAWN if value("text.soft_hyphen_no_room") else UNDRAWN - {SOFT_HYPHEN}


def unknown_tag(written: str) -> str:
    """What a tag outside the markup's set shows: itself, as written."""
    return written if value("text.unknown_tag_shown") else ""


def break_rules() -> SBreakRules:
    """How 117 breaks and cuts a label's text, from the measured records (neutral while ``text`` is switched off)."""
    return SBreakRules(
        value("text.ellipsis"),
        value("text.long_word_splits"),
        not value("text.trailing_blanks_no_room"),
        value("text.leading_blanks_take_room"),
        value("text.clip_reports_plane"),
        value("text.vertical_keeps_whole_lines"),
        value("text.first_line_is_font_height"),
        value("text.picture_centred_counts_whole"),
    )
