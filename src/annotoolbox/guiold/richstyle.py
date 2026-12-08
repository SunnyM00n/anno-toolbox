"""The rich text's computed styles: an element's declarations from the sheet (``richtext.CStyleSheet``) and its
attributes, over what it inherits, in pixels and the font table's faces.

``root_style(metrics, font, ...)`` starts a text; ``computed(element, parent, decl, metrics)`` styles one element.
Which properties inherit follows CSS 2 [I: the engine's own table is not read]; a ``font-size`` in pixels is a cell
height, as the font table's sizes are [I] (docs/ui/old-gui-engine.md 1.4).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from . import measured
from .files import SFont
from .fontfaces import BOLD, COldMetrics
from .richmarkup import SElement

SIDES = ("top", "right", "bottom", "left")
NAMED = {"white": (255, 255, 255), "black": (0, 0, 0), "red": (255, 0, 0), "green": (0, 128, 0),
         "blue": (0, 0, 255), "yellow": (255, 255, 0), "gray": (128, 128, 128), "grey": (128, 128, 128),
         "orange": (255, 165, 0)}  # fmt: skip
ALIGNS = ("left", "center", "right", "justify")
_NUMBER = r"(-?(?:\d+\.?\d*|\.\d+))"


@dataclass(frozen=True)
class SComputed:
    """One element's style: the inherited part first, then its own box (lengths in pixels, ``None``: not set)."""

    color: tuple[int, int, int] = (255, 255, 255)
    gradient: tuple[int, int, int] | None = None  # ``gradient-color``: the colour at the bottom of a line
    font: SFont | None = None
    cell: float = 14.0  # the font's cell height
    is_bold: bool = False
    is_italic: bool = False
    line_height: float | None = None  # None: the font's own line
    align: str = "left"
    is_upper: bool = False  # text-transform: uppercase
    white_space: str = "normal"
    display: str = "inline"
    width: float | None = None
    share: float | None = None  # a ``width`` in percent, as a fraction
    height: float | None = None
    min_width: float | None = None
    max_width: float | None = None
    margin: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)  # top, right, bottom, left
    padding: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    background: str | None = None  # ``background-image``: a background file
    background_color: tuple[int, int, int] | None = None
    valign: str = "baseline"
    overflow: str = "visible"  # ``dotted``: a line cut with dots
    spacing: float = 0.0  # a table's ``border-spacing``
    marker: str | None = None  # ``list-style-image``: a list item's background picture, inherited

    @property
    def is_block(self) -> bool:
        return self.display in ("block", "list-item", "table", "table-row", "table-cell", "table-row-group",
                                "table-header-group", "table-footer-group")  # fmt: skip


def color(value: str | None) -> tuple[int, int, int] | None:
    """``#rrggbb``, ``#rgb``, ``rrggbb`` (``<font color>``) or a colour name."""
    text = (value or "").strip().lower()
    if re.fullmatch(r"#?[0-9a-f]{6}", text):
        digits = text.lstrip("#")
        return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16)
    if re.fullmatch(r"#[0-9a-f]{3}", text):
        return int(text[1] * 2, 16), int(text[2] * 2, 16), int(text[3] * 2, 16)
    return NAMED.get(text)


def length(value: str | None, em: float, whole: float | None = None) -> float | None:
    """A length in pixels: ``12px``, ``12``, ``0.6em`` (of ``em``), ``50%`` (of ``whole``); None for none."""
    match = re.fullmatch(rf"\s*{_NUMBER}\s*(px|em|%|pt)?\s*", value or "")
    if match is None:
        return None
    number, unit = float(match.group(1)), match.group(2)
    if unit == "%":
        return number / 100.0 * whole if whole is not None else None
    return number * {"em": em, "pt": 4.0 / 3.0}.get(unit or "", 1.0)


def share(value: str | None) -> float | None:
    match = re.fullmatch(rf"\s*{_NUMBER}\s*%\s*", value or "")
    return float(match.group(1)) / 100.0 if match else None


def picture(value: str | None) -> str | None:
    """A ``url("data\\...")``'s game path, lower case, forward slashes."""
    match = re.fullmatch(r"\s*url\(\s*[\"']?([^\"')]+)[\"']?\s*\)\s*", value or "")
    return re.sub(r"[\\/]+", "/", match.group(1)).lower() if match else None


def root_style(metrics: COldMetrics, font: SFont | None, color: tuple[int, int, int], align: str = "left",
               white_space: str = "normal") -> SComputed:  # fmt: skip
    """The style a label's text starts from: its font at its cell, its colour, its alignment, a block."""
    style = metrics.style_of(font)
    return SComputed(color=color, font=font, cell=style.size, is_bold=style.is_bold, align=align,
                     white_space=white_space, display="block")  # fmt: skip


def computed(element: SElement, parent: SComputed, decl: dict[str, str], metrics: COldMetrics) -> SComputed:
    """``element``'s style: ``decl`` (the sheet's merged declarations) and its attributes over ``parent``'s
    inherited part."""
    out = SComputed(parent.color, parent.gradient, parent.font, parent.cell, parent.is_bold, parent.is_italic,
                    parent.line_height, parent.align, parent.is_upper, parent.white_space,
                    marker=parent.marker)  # fmt: skip
    if "list-style-image" in decl:
        out = replace(out, marker=picture(decl["list-style-image"]))
    out = _font(out, decl, parent, metrics)
    attrs = element.attrs
    if element.name == "font" and color(attrs.get("color")) is not None:
        out = replace(out, color=color(attrs.get("color")))  # type: ignore[arg-type]
    if color(decl.get("color")) is not None:
        # [M] the gradient's bottom colour stays inherited (``measured`` ``gradient_stays_inherited``)
        kept = out.gradient if measured.value("gradient_stays_inherited") else None
        out = replace(out, color=color(decl.get("color")), gradient=kept)  # type: ignore[arg-type]
    if "gradient-color" in decl:
        out = replace(out, gradient=color(decl["gradient-color"]))
    return _box(_text(out, decl, attrs), decl, attrs)


def _font(out: SComputed, decl: dict[str, str], parent: SComputed, metrics: COldMetrics) -> SComputed:
    for family in (decl.get("font-family") or "").split(","):
        found = metrics.by_family(family) if family.strip() else None
        if found is not None:
            out = replace(out, font=found)
            break
    size = length(decl.get("font-size"), parent.cell, parent.cell)
    if size:
        out = replace(out, cell=metrics.cell(out.font, size))
    weight = (decl.get("font-weight") or "").strip().lower()
    if weight:
        out = replace(out, is_bold=weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= BOLD))
    slant = (decl.get("font-style") or "").strip().lower()
    if slant:
        out = replace(out, is_italic=slant in ("italic", "oblique"))
    line = (decl.get("line-height") or "").strip()
    if line:
        number = re.fullmatch(_NUMBER, line)
        out = replace(out, line_height=float(line) * out.cell if number else length(line, out.cell, out.cell))
    return out


def _text(out: SComputed, decl: dict[str, str], attrs: dict[str, str]) -> SComputed:
    align = (decl.get("text-align") or attrs.get("align") or "").strip().lower()
    if align in ALIGNS:
        out = replace(out, align=align)
    transform = (decl.get("text-transform") or "").strip().lower()
    if transform:
        out = replace(out, is_upper=transform == "uppercase")
    white = (decl.get("white-space") or "").strip().lower()
    if white in ("normal", "nowrap", "pre", "pre-line", "pre-wrap"):
        out = replace(out, white_space=white)
    return out


def _sides(decl: dict[str, str], name: str, em: float) -> tuple[float, float, float, float]:
    """``margin`` / ``padding``: the shorthand's one to four values (top, right, bottom, left), then each side's own."""
    parts = [length(part, em) or 0.0 for part in (decl.get(name) or "").split()]
    if len(parts) == 1:
        base = parts * 4
    elif len(parts) == 2:
        base = parts * 2
    elif len(parts) == 3:
        base = [*parts, parts[1]]
    else:
        base = parts[:4] if len(parts) >= 4 else [0.0] * 4
    own = [decl.get(f"{name}-{side}") for side in SIDES]
    return tuple((length(value, em) or 0.0) if value is not None else base[i] for i, value in enumerate(own))  # type: ignore[return-value]


def _box(out: SComputed, decl: dict[str, str], attrs: dict[str, str]) -> SComputed:
    em = out.cell
    width = decl.get("width") or attrs.get("width")
    height = decl.get("height") or attrs.get("height")
    valign = (decl.get("vertical-align") or attrs.get("valign") or "").strip().lower()
    margin, padding = _sides(decl, "margin", em), _sides(decl, "padding", em)
    spacing = length((decl.get("border-spacing") or "").split(" ")[0], em)
    return replace(out, display=(decl.get("display") or "inline").strip().lower(), width=length(width, em),
                   share=share(width), height=length(height, em),
                   min_width=length(decl.get("min-width"), em), max_width=length(decl.get("max-width"), em),
                   margin=margin, padding=padding, background=picture(decl.get("background-image")),
                   background_color=color(decl.get("background-color") or attrs.get("bgcolor")),
                   valign=valign or "baseline", overflow=(decl.get("overflow") or "visible").strip().lower(),
                   spacing=spacing if spacing is not None else 0.0)  # type: ignore[arg-type]  # fmt: skip


def line_of(style: SComputed, metrics: COldMetrics) -> tuple[float, float, float]:
    """A style's line: its height (``line-height``, else the font's line), the font's own line and its ascent."""
    sized = metrics.sized(style.font, style.cell, style.is_bold)
    return (style.line_height if style.line_height else sized.first), sized.first, sized.ascent
