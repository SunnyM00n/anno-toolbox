"""A label of the preview: its text (one held from the running game, a binding's, the stored one, the localized one,
its text expressions filled), its style from the label and its text style file, its size by its sizing mode.

``label(ctx, node, overrides, host)`` is the entry (``ctx`` is the preview's ``layout.Context``, ``host`` places the
widgets of pictures inside the text); the rules are docs/ui/117/layout.md ("Labels") and docs/ui-editor.md ("The
preview", text), the markup ``textmarkup`` and the glyph data ``textmetrics``.
"""

from __future__ import annotations

import re
import weakref
from dataclasses import replace
from typing import Protocol

from ..formats import phoenixedit
from ..uicore import linebreak, textruns
from ..uicore.drawlist import SDrawItem
from ..uicore.matrices import Matrix, mul, scale, translate
from ..uicore.textstyle import EAlign, EVerticalAlign, STextStyle, aligned_offset
from . import (
    baseline,
    elements,
    fields,
    glyphfaces,
    placeholders,
    scopeinfo,
    textmarkup,
    textmetrics,
    textnumbers,
)
from .components import textsizing

TEXT = phoenixedit.BUILTIN["Text"]  # a label's Text, the built-in a binding writes
HTML = phoenixedit.BUILTIN["Html"]  # its Html
BASE_COLOR, OUTLINE_COLOR = phoenixedit.BUILTIN["BaseColor"], phoenixedit.BUILTIN["OutlineColor"]  # its text colours
SHADOW_COLOR = phoenixedit.BUILTIN["ShadowColor"]
LOCALIZATION_ID = phoenixedit.BUILTIN["LocalizationId"]  # its LocalizationId
PLANE = phoenixedit.BUILTIN["TextPlane"]  # its TextPlane
LEADING = phoenixedit.BUILTIN["Leading"]  # its Leading, over its text style's
# a text expression the game's own texts answer: another line by its id
TEXT_REFERENCE = re.compile(r"Text:GetText\((-?\d+)\)")
EXPRESSION_NUMBER = str(dict(placeholders.NUMBERS)["count"])  # a number format's placeholder [I]
MODE_IDS = {  # the built-ins a binding writes a label's layout modes through
    name: phoenixedit.BUILTIN[name]
    for name in (
        "HorizontalSizing",
        "VerticalSizing",
        "AlignmentX",
        "AlignmentY",
        "HorizontalOverflow",
        "VerticalOverflow",
    )
}
OUTLINE_SIZE = 0.04  # the fonts' OutlineSize in font sizes (all shipped fonts)
NARROW = 2.0  # a wrap width below this many font sizes is a run-time width the preview lacks


class IPlaces(Protocol):
    """What a label asks of the layout that places it: the size and the draw items of a widget file placed with given
    inputs."""

    def template_size(self, root: dict, key: str, inputs: dict, owner: str | None = None) -> tuple[float, float]: ...

    def picture_items(self, key: str, root: dict, inputs: dict, matrix: Matrix, paint, owner) -> list[SDrawItem]: ...


def label(ctx, node: dict, overrides: dict, host: IPlaces | None = None) -> tuple[str, STextStyle, tuple[float, float]]:
    """A label's text, style and box: per axis the plane's size, the shown text's, the larger or the smaller, as its
    sizing mode says (``sized``); ``style.plane`` is the rectangle the text aligns in, ``style.origin`` where the box
    starts in it."""
    text, style = label_text(ctx, node, overrides), text_style(ctx, node, overrides)
    if style.is_html:
        markup = textmarkup.parse(text.replace("\r\n", "\n"))
        style.inline = tuple(inline_size(ctx, node, picture, host) for picture in markup.inline)
        style.runs = text_runs(ctx, markup)
    width, height = _pair(overrides.get((PLANE,), fields.get(node, "TextPlane")))
    if style.is_wrapping and 0 < width < NARROW * style.size and ctx.m_is_design_view:
        style.is_wrapping, width = False, 0.0  # the game binds the width at run time; one word a line helps no one
    style.plane = (width, height)  # a measure reads the height for the vertical overflow modes
    text_width, text_height = ctx.text_size(text, style, width)
    if ctx.m_is_design_view:  # a plane of 0 is set at run time (a binding); the design view takes the shown text's size
        width, height = width or text_width, height or text_height
    style.plane, style.shown = (width, height), (text_width, text_height)
    modes = (mode(node, overrides, "HorizontalSizing"), mode(node, overrides, "VerticalSizing"))
    style.origin = box_origin(style, modes, (text_width, text_height))
    return text, style, (sized(modes[0], width, text_width), sized(modes[1], height, text_height))


def inline_size(ctx, node: dict, picture: textmarkup.SInline, host: IPlaces | None) -> tuple[float, float] | None:
    """A picture inside a label's text: an ``img`` as wide and high as it says; a custom entity the size of the widget
    file its tag places through the label's ``LoadableAssetGroup``, with the entity's properties as the file's inputs
    (layout.md "Fonts, as the game measures them"). None where neither is known."""
    if picture.kind == "img":
        return picture.size
    found = _entity(ctx, node, picture)
    if found is None or host is None:
        return None
    key, placed, inputs, (scale_x, scale_y) = found
    width, height = host.template_size(placed, key, inputs)
    return width * scale_x, height * scale_y


def _entity(ctx, node: dict, picture: textmarkup.SInline) -> tuple[str, dict, dict, tuple[float, float]] | None:
    """The widget file a custom entity places: its key, its root, the inputs the entity's properties give it and the
    scale of the placing instance in the label's asset group; None where there is none."""
    if picture.kind != "entity":
        return None
    instance = textmarkup.association(ctx.root, fields.get(node, "LoadableAssetGroup"), picture.name)
    key = fields.get(instance, "Template") if instance is not None else None
    placed = ctx.root(key) if key else None
    if instance is None or key is None or placed is None:
        return None
    declared = {info["name"]: info for info in scopeinfo.root_info(ctx, placed).props}
    inputs = {
        declared[name]["uid"]: _typed(value, declared[name]["default"])
        for name, value in picture.properties
        if name in declared
    }
    factors = fields.get(instance, "Scale", (1.0, 1.0, 1.0)) or (1.0, 1.0, 1.0)
    return key, placed, inputs, (factors[0], factors[1])


def text_runs(ctx, markup: textmarkup.SMarkup) -> tuple[textruns.STextRun, ...]:
    """The measured text in runs of one look: bold, italic and the colour a ``<font color>`` names; () where the whole
    text has the label's own look and holds no picture."""
    if not markup.inline and not any(run.is_bold or run.is_italic or run.color for run in markup.runs):
        return ()
    return tuple(
        textruns.STextRun(run.text, run.is_bold, run.is_italic, font_color(ctx, run.color) if run.color else None)
        for run in markup.runs
    )


def font_color(ctx, name: str) -> tuple[int, int, int] | None:
    """The colour a ``<font color>`` gives: ``#RRGGBB``, or a palette entry by its ``ColorName`` (the game reports the
    name resolved: layout.md "Rich text"); None for one it does not know (the label's own colour [I])."""
    if name.startswith("#"):
        try:
            digits = bytes.fromhex(name[1:])
        except ValueError:
            return None
        return (digits[0], digits[1], digits[2]) if len(name) == 7 and len(digits) == 3 else None
    known = _g_color_names.get(ctx.m_files)
    if known is None:
        known = _g_color_names[ctx.m_files] = {}
        for entry in ctx.m_files.of_kind("PA"):
            root = ctx.m_files.root(entry.key)
            for color in phoenixedit.objects(root, "Colors") if root is not None else []:
                label = fields.get(color, "e12ebfee")  # ColorName
                if isinstance(label, str):
                    known[label] = (entry.key, int(fields.get(color, "46a17a33", 0) or 0))
    guid, ident = known.get(name, (None, 0))
    return ctx.palette(guid).get(ident) if guid else None


_g_color_names: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # files -> {ColorName: (palette, entry)}


def reset_color_names() -> None:
    """Forget the read palette names (a changed install, the tests)."""
    _g_color_names.clear()


def shade(style: STextStyle, tint: tuple[int, int, int]) -> None:
    """The style's colours, the runs' own too, multiplied by what the widgets above hand down [I for the runs']."""

    def under(color: tuple[int, int, int]) -> tuple[int, int, int]:
        red, green, blue = (own * channel // 255 for own, channel in zip(color, tint, strict=True))
        return red, green, blue

    style.color = under(style.color)
    style.runs = tuple(replace(run, color=under(run.color)) if run.color else run for run in style.runs)


def picture_items(ctx, node: dict, text: str, style: STextStyle, size_px: tuple[float, float], world: Matrix,
                  host: IPlaces, paint, owner) -> list[SDrawItem]:  # fmt: skip
    """The draw items of the widget files the pictures inside a label's text place, where the laid lines put them: each
    centred on its line's height (layout.md "Rich text"). ``img`` pictures are not drawn (no shipped text has one)."""
    if not style.inline:
        return []
    markup = textmarkup.parse(text.replace("\r\n", "\n"))
    sized = (
        style.face.sized(style.size, style.numbers_style in textmetrics.TABULAR, style.has_standard_ligatures)
        if style.face is not None
        else linebreak.estimate(style.size)  # [I] a font without glyph data is measured by the backend only
    )
    width, height = (plane or box for plane, box in zip(style.plane, size_px, strict=True))
    laid = linebreak.lay_out(
        markup.plain, style, width if style.is_wrapping or style.cut else 0.0, height if style.vcut else 0.0, sized
    )
    top = text_top(style.valign, height, laid.height_px, sized.ascent, laid.first, laid.rise)
    out = []
    for line in textruns.placed_lines(laid, markup.plain, style.align, width, sized, style.inline):
        for piece in textruns.pieces(line, style.runs, sized, style.inline):
            found = _entity(ctx, node, markup.inline[piece.picture]) if piece.picture >= 0 else None
            size = style.inline[piece.picture] if found is not None else None
            if found is None or size is None:
                continue
            key, root, inputs, factors = found
            y = top + line.y + (line.height - size[1]) / 2
            matrix = mul(world, mul(translate(line.x + piece.x, y), scale(*factors)))
            out += host.picture_items(key, root, inputs, matrix, paint, owner)
    return out


def _typed(value: str, default) -> object:
    """An entity property's text as the type of the property's default (a number or a flag), else as text."""
    try:
        if isinstance(default, bool):
            return value.strip().lower() in ("1", "true")
        if isinstance(default, int):
            return int(value)
        if isinstance(default, float):
            return float(value)
    except ValueError:
        pass
    return value


# ``AlignmentY`` as the ``EAlign`` that places the same way down the room; the others stay at the start
_DOWN: dict[int, EAlign] = {EVerticalAlign.CENTER: EAlign.CENTER, EVerticalAlign.BOTTOM: EAlign.RIGHT}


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
    return tuple(value if text else 0.0 for value, text in zip(origin, texts, strict=True))


def sized(mode, plane: float, shown: float) -> float:
    """One axis of a label's box by its sizing mode (``TextBoxSizing``): 0 the plane, 1 the shown text, 2 the larger,
    3 the smaller (layout.md "Labels")."""
    return {1: shown, 2: max(plane, shown), 3: min(plane, shown)}.get(int(mode or 0), plane)


def text_top(valign: int, plane: float, height_px: float, ascent: float, first: float, rise: float = 0.0) -> float:
    """Where a text of ``height_px`` starts in a plane of ``plane`` by its ``AlignmentY``: 0 top, 1 centred, 2 the last
    line's baseline on the plane's bottom edge, 3 bottom; ``first`` is the height of the first line (the font's own),
    ``rise`` how far a top-aligned text starts above the plane for a taller picture, all in the label's own units
    (layout.md "The text probe")."""
    if valign == EVerticalAlign.CENTER:
        return (plane - height_px) / 2
    if valign == EVerticalAlign.BASELINE:
        return plane - (height_px - first) - ascent
    return plane - height_px if valign == EVerticalAlign.BOTTOM else -rise


def _pair(value) -> tuple[float, float]:
    if isinstance(value, (tuple, list)) and len(value) >= 2 and all(isinstance(v, (int, float)) for v in value[:2]):
        return float(value[0]), float(value[1])
    return 0.0, 0.0


def label_text(ctx, node: dict, overrides: dict) -> str:
    """What a label shows: the game's held text, else the line its ``LocalizationId`` names over any text (as the
    game does: docs/ui-editor.md "What the preview fills"), else a binding's text, else its stored text. A filler a
    binding got from the preview (``placeholders.TEXTS``) gives way to the baseline's text. Its text expressions are
    filled (``expressions``)."""
    live = elements.held_for(ctx.m_live_text, elements.SElement(node, "label"))
    if live is not None:  # the game's own text, held by an optional panel, in place of the sample value
        return live
    loca = overrides[(LOCALIZATION_ID,)] if (LOCALIZATION_ID,) in overrides else fields.get(node, "LocalizationId")
    loca = loca if isinstance(loca, str) else ""
    line = ctx.m_files.text_of(loca, ctx.m_language) if loca else None
    if line:  # the id wins over a text a binding or the file holds (the dumps: every label with both shows the line)
        return expressions(ctx, line)
    text = overrides.get((TEXT,))
    if not text or (isinstance(text, str) and placeholders.is_filler(text)):
        stored = fields.get(node, "Text") if text is None else None  # a binding that wrote "" keeps it empty
        shown = overrides.get(baseline.BASELINE_TEXT)  # set only where the text is a filler or none (``baseline``)
        text = shown if shown is not None else text or stored or (f"[{loca}]" if loca else "")
    # a game object is no text (a list's reference)
    return expressions(ctx, str(text)) if isinstance(text, (str, int, float)) else ""


def expressions(ctx, text: str, depth: int = 2) -> str:
    """``text`` with its expressions ``{...}`` filled as the game fills them when it draws the text: another line of
    the game's texts (``depth`` lines deep). Any other, by ``ctx.m_variables``: ``written`` stays as the text writes
    it, ``sample`` shows a number of the kind its format states (else stays written), and "" (the checks) a stand-in
    they do not judge (docs/ui/phoenix-engine.md section 3.5)."""
    variables = getattr(ctx, "m_variables", "")

    def resolve(expression: str, number_format: str) -> str | None:
        match = TEXT_REFERENCE.fullmatch(expression)
        line = ctx.m_files.texts(ctx.m_language).get(int(match.group(1))) if match and depth else None
        if line is not None:
            return expressions(ctx, line, depth - 1)
        if variables == "sample":
            return textnumbers.variable(ctx.m_files, ctx.m_language, expression, number_format)
        if variables:
            return None
        return EXPRESSION_NUMBER if number_format else placeholders.TEXTS["short"]

    return textmarkup.evaluate(text, resolve)


def mode(node: dict, overrides: dict | None, name: str) -> int:
    """One of a label's layout modes (alignment, sizing, overflow): what a binding writes, else what the label stores
    (the text files bind them all from what the placing file sets: layout.md "Labels"); a value outside the mode's
    entries is not one the game would write, the stored one stays."""
    stored = int(fields.get(node, name, 0) or 0)
    value = (overrides or {}).get((MODE_IDS[name],))
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value < len(fields.ENUMS[name]):
        return stored
    return int(value)


def _written_colors(ctx, style: STextStyle, overrides: dict) -> None:
    """A label's ``BaseColor``, ``OutlineColor`` and ``ShadowColor`` as written over its text style's."""
    base, outline, shadow = (
        ctx.written_rgb(overrides[(uid,)]) if (uid,) in overrides else None
        for uid in (BASE_COLOR, OUTLINE_COLOR, SHADOW_COLOR)
    )
    if base is not None:
        style.color = base
    if style.outline and outline is not None:
        style.outline = (outline, *style.outline[1:])
    if style.shadow and shadow is not None:
        style.shadow = (shadow, *style.shadow[1:])


def text_style(ctx, node: dict, overrides: dict | None = None) -> STextStyle:
    style = STextStyle()
    style_root = ctx.root(fields.get(node, "TextStyle"))
    if style_root is not None:
        style.size = float(fields.get(style_root, "Size", 24.0) or 24.0)
        style.color = ctx.tint(style_root, "BaseColor")
        style.is_bold, style.is_italic = bool(fields.get(style_root, "Bold")), bool(fields.get(style_root, "Italic"))
        style.font = fields.get(style_root, "LocalizedFont")
        style.leading = float(fields.get(style_root, "Leading", 1.2) or 1.2)
        if ctx.m_fonts is not None:
            style.family, factor = ctx.m_fonts(style.font, ctx.m_language)
            style.size *= factor
        own = textsizing.own((overrides or {}).get((textsizing.OWN_FACTOR,)))
        style.size *= (
            ctx.m_text_sizing if own is None else own
        )  # the label's own factor, else the scene's (textsizing.py)
        style.face = glyphfaces.face(ctx.m_files, style.font, ctx.m_language) if style.font else None
        style.numbers_style = int(fields.get(style_root, "NumbersStyle", 0) or 0)
        style.has_standard_ligatures = fields.get(style_root, "StandardLigatures") is not False
        if fields.get(style_root, "ShadowEnabled"):
            style.shadow = (ctx.tint(style_root, "ShadowColor"), float(fields.get(style_root, "ShadowAlpha", 1.0)),
                            float(fields.get(style_root, "ShadowDistance", 2.0)), float(fields.get(style_root, "ShadowAngle", 45.0)))  # fmt: skip
        if fields.get(style_root, "OutlineEnabled"):
            style.outline = (ctx.tint(style_root, "OutlineColor"), float(fields.get(style_root, "OutlineAlpha", 1.0)))
            style.outline_size = OUTLINE_SIZE
    _written_colors(ctx, style, overrides or {})
    leading = (overrides or {}).get((LEADING,))
    if isinstance(leading, (int, float)) and not isinstance(leading, bool) and leading > 0:
        style.leading = float(leading)
    html = (overrides or {}).get((HTML,))
    style.is_html = bool(fields.get(node, "Html") if html is None else html)
    style.align = fields.alignment_index(mode(node, overrides, "AlignmentX"))
    style.valign = mode(node, overrides, "AlignmentY")
    overflow = mode(node, overrides, "HorizontalOverflow")
    style.is_wrapping, style.is_clipping = overflow == 1, overflow in (2, 3, 4)
    style.cut = {3: "character", 4: "ellipsis"}.get(overflow, "")
    # 117 cuts to whole lines in all three modes; its LineSpacing and LetterSpacing change no size (layout.md)
    style.vcut = {1: "ellipsis", 2: "line", 3: "line"}.get(mode(node, overrides, "VerticalOverflow"), "")
    if fields.get(node, "VerticalSizing") is None:  # an older game's label: its line spacing is still a factor
        style.leading *= float(fields.get(node, "LineSpacing", 1.0) or 1.0)
    return style
