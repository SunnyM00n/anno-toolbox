"""Our rich-text engine for 2070's markup and style sheet: blocks, lines of mixed styles, inline blocks, pictures inside
a text, background pictures behind boxes and the gradient, laid out into the core's draw items.

``CRichLayout(metrics, sheet, resources).lay_out(root, style, width)`` is the entry: a parsed text
(``richmarkup.parse``) in a root style (``richstyle.root_style``) at a width (None: as wide as it needs) gives a
``richbox.SLaid``: its size, its draw items (``uicore.drawlist.SDrawItem``, in the text's own pixels from its top
left) and its boxes. Tables are ``richtables``. The box model follows CSS 2 where the engine's own is not read; every
such rule is marked [I] (docs/ui/old-gui-engine.md, "O4: what is built").
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, replace

from ..uicore import linebreak
from ..uicore.drawlist import SDrawItem, SPictureRef
from ..uicore.matrices import translate
from ..uicore.textstyle import EAlign, STextStyle, aligned_offset
from . import measured, richstyle, richtables
from .fontfaces import COldMetrics
from .richbox import BACKGROUND, ICON, PICTURE, SLaid, SRichBox, backdrop, content_width
from .richmarkup import SElement
from .richstyle import SComputed
from .richtext import CStyleSheet, Step

_SPACES = re.compile(r"[ \t\r\f]+")
Advance = Callable[[str, SComputed], float]  # a run's width in a style
HOLDS_BLOCKS = frozenset({"p", "table", "div", "ul", "ol", "hr"})
_ALIGNS = {"center": EAlign.CENTER, "right": EAlign.RIGHT}  # ``text-align``; every other value starts a line left


@dataclass(frozen=True)
class SResources:
    """The sizes of what a text names: an icon's cell by its GUID, a loose picture's by its path and a background's
    own size by its file (None: unknown)."""

    icon_size: Callable[[str], tuple[float, float] | None] = lambda _guid: None
    picture_size: Callable[[str], tuple[float, float] | None] = lambda _path: None
    background_size: Callable[[str], tuple[float, float] | None] = lambda _path: None


@dataclass
class _SAtom:
    """A piece of a line: a word, a blank, a forced break, or a box (an inline block, a picture) laid out at (0, 0)."""

    kind: str  # word, space, break, box
    style: SComputed
    text: str = ""
    width: float = 0.0
    height: float = 0.0  # a box's
    laid: SLaid | None = None


@dataclass
class _SLine:
    atoms: list[_SAtom]
    is_last: bool  # the last of its paragraph: not justified


class CRichLayout:
    """One style sheet and font table, laying out texts."""

    def __init__(self, metrics: COldMetrics, sheet: CStyleSheet, resources: SResources | None = None) -> None:
        self.m_metrics, self.m_sheet, self.m_resources = metrics, sheet, resources or SResources()

    def style(self, element: SElement, parent: SComputed, ancestors: tuple[Step, ...]) -> SComputed:
        decl = self.m_sheet.declarations(element.step, ancestors)
        return richstyle.computed(element, parent, decl, self.m_metrics)

    def advance(self, text: str, style: SComputed) -> float:
        return self.m_metrics.sized(style.font, style.cell, style.is_bold).advance(text)

    def lay_out(self, root: SElement, style: SComputed, width: float | None,
                ancestors: tuple[Step, ...] = ()) -> SLaid:  # fmt: skip
        """A text's content in a block of ``width`` (None: unbounded, as wide as its widest line)."""
        return self.flow(root.children, style, ancestors, width)

    def flow(self, children: list, style: SComputed, ancestors: tuple[Step, ...], width: float | None,
             height: float | None = None) -> SLaid:  # fmt: skip
        """A block's content: its inline content in lines, its block children one below the other, their vertical
        margins added, not collapsed [I]. ``width`` 0 lays each word on a line of its own: the narrowest width.
        ``height``: the lines of a block that holds only lines are cut there (``lines``)."""
        out, atoms = SLaid(0.0, 0.0), []
        if any(
            isinstance(child, SElement) and _is_block(child, self.style(child, style, ancestors)) for child in children
        ):
            height = None

        def place(laid: SLaid) -> None:
            out.add(laid, 0.0, out.height)
            out.width, out.height = max(out.width, laid.width), out.height + laid.height

        for child in children:
            child_style = self.style(child, style, ancestors) if isinstance(child, SElement) else style
            if isinstance(child, SElement) and _is_block(child, child_style):
                if any(atom.kind != "space" for atom in atoms):
                    place(self.lines(atoms, style, width))
                atoms = []
                if child_style.display != "none":
                    place(self.block(child, child_style, ancestors, width))
            else:
                atoms += self.atoms(child, style, ancestors, width)
        if any(atom.kind != "space" for atom in atoms):
            place(self.lines(atoms, style, width, height))
        return out

    def block(self, element: SElement, style: SComputed, ancestors: tuple[Step, ...], width: float | None) -> SLaid:
        """A block box: its margins, its padding, its width (its own, a share of ``width``, else what ``width``
        leaves, else its content's), its height (its own, else its content's) and its background behind it."""
        if style.display == "table":
            return richtables.lay_table(self, element, style, ancestors, width)
        top, right, bottom, left = style.margin
        pad_top, pad_right, pad_bottom, pad_left = style.padding
        inner = content_width(style, width, right + left + pad_right + pad_left)
        if element.name in ("icon", "img"):  # a picture made a block holds no children
            atoms = self.picture(element, style)
            laid = atoms[0].laid if atoms and atoms[0].laid is not None else SLaid(0.0, 0.0)
        else:
            laid = self.flow(element.children, style, (*ancestors, element.step), inner)
        used = inner if inner is not None else laid.width
        height = style.height if style.height is not None else laid.height
        if element.name == "hr" and style.height is None:
            height = style.cell  # [I] html4.css's ``1em``, of the line it rules
        box = (left, top, used + pad_left + pad_right, height + pad_top + pad_bottom)
        out = SLaid(
            left + box[2] + right, top + box[3] + bottom, backdrop(style, box), [SRichBox("block", element.name, box)]
        )
        out.add(laid, left + pad_left, top + pad_top)
        if style.display == "list-item" and style.marker:
            out.items += self.marker(style, laid, (left + pad_left, top + pad_top))
        return out

    def marker(self, style: SComputed, content: SLaid, at: tuple[float, float]) -> list[SDrawItem]:
        """A list item's ``list-style-image`` at its own size, ending where the content starts at ``at`` and centred
        on the first line [M] (``measured`` ``list_marker_place``)."""
        size = self.m_resources.background_size(style.marker or "")
        if size is None or not measured.value("list_marker_place"):
            return []
        first = next((box.rect[3] for box in content.boxes if box.kind == "line"), None)
        line = richstyle.line_of(style, self.m_metrics)[0] if first is None else first
        place = translate(at[0] - size[0], at[1] + (line - size[1]) / 2)
        return [SDrawItem("image", place, size, picture=SPictureRef(style.marker or "", BACKGROUND))]

    def atoms(self, child, style: SComputed, ancestors: tuple[Step, ...], width: float | None) -> list[_SAtom]:
        """The inline pieces of a text piece or an inline element (its children styled by it)."""
        if isinstance(child, str):
            return self.words(child, style)
        own = self.style(child, style, ancestors)
        if child.name == "br":
            return [_SAtom("break", own)]
        if child.name in ("icon", "img"):
            return self.picture(child, own)
        if own.display == "inline-block":
            inline = replace(own, display="block")
            laid = self.block(child, inline, ancestors, self.shrink_width(child, inline, ancestors, width))
            laid.boxes[:1] = [replace(box, kind="inline-block") for box in laid.boxes[:1]]
            return [_SAtom("box", own, width=laid.width, height=laid.height, laid=laid)]
        out: list[_SAtom] = []
        for inner in child.children if own.display != "none" else ():
            out += self.atoms(inner, own, (*ancestors, child.step), width)
        return out

    def shrink_width(self, element: SElement, style: SComputed, ancestors: tuple[Step, ...],
                     width: float | None) -> float | None:  # fmt: skip
        """The width an inline block is laid in: the width around it where it sets its own; else what it holds, at
        most the width around it (shrink to fit) [I]."""
        if style.width is not None or (style.share is not None and width is not None):
            return width
        outside = sum(style.margin[1::2]) + sum(style.padding[1::2])
        natural = self.flow(element.children, style, (*ancestors, element.step), None).width
        natural = max(natural, style.min_width or 0.0)
        natural = min(natural, style.max_width) if style.max_width is not None else natural
        return natural + outside if width is None else min(width, natural + outside)

    def words(self, text: str, style: SComputed) -> list[_SAtom]:
        """A text piece as words and blanks: blanks collapse unless the style keeps them (``pre``), a new line breaks
        the line [I]."""
        text = text.upper() if style.is_upper else text
        out: list[_SAtom] = []
        for index, line in enumerate(text.split("\n")):
            if index:
                out.append(_SAtom("break", style))
            kept = line if style.white_space.startswith("pre") else _SPACES.sub(" ", line)
            for part in re.split(r"( +)", kept):
                if part:
                    out.append(_SAtom("space" if part.isspace() else "word", style, part, self.advance(part, style)))
        return out

    def picture(self, element: SElement, style: SComputed) -> list[_SAtom]:
        """An ``<icon>`` (``type="autosize"``: as high as the line, its cell's aspect kept [I]; else the class's size,
        else its cell's) or an ``<img>`` (its ``width`` / ``height``, else the class's, else its own size)."""
        attrs = element.attrs
        if element.name == "icon":
            guid = attrs.get("guid", "")
            ref, own = SPictureRef(f"icon:{guid}", ICON), self.m_resources.icon_size(guid)
        else:
            source = attrs.get("src", "")
            if not source or "[" in source:  # a [TAG] the game fills
                return []
            ref, own = SPictureRef(source, PICTURE), self.m_resources.picture_size(source)
        own = own or (style.cell, style.cell)
        # [M] a block picture has no line to be as high as (``measured`` ``block_picture_keeps_size``)
        is_inline = style.display != "block" or not measured.value("block_picture_keeps_size")
        if is_inline and element.name == "icon" and attrs.get("type", "").lower() == "autosize":  # also "AUTOSIZE"
            height = richstyle.line_of(style, self.m_metrics)[0]
            size = (height * own[0] / max(1.0, own[1]), height)
        else:
            size = sized_box(style.width, style.height, own)
        laid = SLaid(size[0], size[1], [SDrawItem("image", translate(0.0, 0.0), size, picture=ref)])
        return [_SAtom("box", style, width=size[0], height=size[1], laid=laid)]

    def lines(self, atoms: list[_SAtom], style: SComputed, width: float | None, height: float | None = None) -> SLaid:
        """Inline pieces broken into lines inside ``width`` and placed: aligned by the block's ``text-align``, a
        justified line's room shared by its blanks. Where the block's ``overflow`` is ``dotted`` a line is cut with
        dots; with a ``height`` the lines wrap, those past it are dropped (one stays) and the last one kept ends in
        dots [I]."""
        dotted = style.overflow == "dotted"
        wraps = style.white_space in ("normal", "pre-wrap", "pre-line") and (not dotted or height is not None)
        broken = break_lines(atoms, width if wraps else None, self.advance)
        if height is not None:
            broken = self.kept_lines(broken, style, width, height)
        out = SLaid(0.0, 0.0)
        for index, line in enumerate(broken):
            pieces = _trimmed(line.atoms)
            if width is not None and dotted:
                pieces = self.dotted(
                    pieces, width, height is not None and index == len(broken) - 1 and not line.is_last
                )
            laid = self.line(pieces, style, width, line.is_last)
            out.boxes.append(SRichBox("line", "", (0.0, out.height, laid.width, laid.height)))
            out.add(laid, 0.0, out.height)
            out.width, out.height = max(out.width, laid.width), out.height + laid.height
        return out

    def kept_lines(self, broken: list[_SLine], style: SComputed, width: float | None, height: float) -> list[_SLine]:
        """The lines that fit ``height`` (one at least); the last one kept is marked as cut (not ``is_last``)."""
        total, kept = 0.0, 0
        for line in broken:
            total += self.line(_trimmed(line.atoms), style, width, line.is_last).height
            if kept and total > height + 0.5:
                break
            kept += 1
        if kept == len(broken):
            return broken
        return [*broken[: kept - 1], _SLine(broken[kept - 1].atoms, False)]

    def dotted(self, pieces: list[_SAtom], width: float, is_forced: bool = False) -> list[_SAtom]:
        """A line wider than ``width`` cut to whole characters with dots after it, as a label's dots cut
        (``measured.BREAK_RULES``) [I]; ``is_forced``: the dots follow a line that fits too (the last line kept)."""
        if not is_forced and sum(atom.width for atom in pieces) <= width:
            return pieces
        while pieces:
            last, before = pieces[-1], sum(atom.width for atom in pieces[:-1])
            if last.kind == "word":
                cut = linebreak.cut_line(
                    last.text, lambda text, at=before, own=last.style: at + self.advance(text, own), width,
                    True, measured.BREAK_RULES, is_forced=True)  # fmt: skip
                if (
                    cut != measured.BREAK_RULES.ellipsis
                ):  # the dots alone: none of the word fits, so they follow the one before
                    return [*pieces[:-1], _SAtom("word", last.style, cut, self.advance(cut, last.style))]
            pieces = _trimmed(pieces[:-1])
        return []

    def line(self, pieces: list[_SAtom], style: SComputed, width: float | None, is_last: bool) -> SLaid:
        """One line box: the text on one baseline (each run's half leading above its glyph cell), a box or a picture
        centred on the line [I], the line as high as its tallest part; an empty line is the block's own line."""
        if not pieces:
            return SLaid(0.0, richstyle.line_of(style, self.m_metrics)[0])
        runs = [richstyle.line_of(atom.style, self.m_metrics) for atom in pieces if atom.kind != "box"]
        above = max(((line - font) / 2 + ascent for line, font, ascent in runs), default=0.0)
        below = max((line - (line - font) / 2 - ascent for line, font, ascent in runs), default=0.0)
        height = max([above + below] + [atom.height for atom in pieces if atom.kind == "box"])
        baseline = (height - above - below) / 2 + above
        used = sum(atom.width for atom in pieces)
        room = width - used if width is not None else 0.0
        blanks = sum(atom.kind == "space" for atom in pieces)
        stretch = room / blanks if style.align == "justify" and not is_last and blanks and room > 0 else 0.0
        x = aligned_offset(room, _ALIGNS.get(style.align, EAlign.LEFT)) if room > 0 else 0.0
        out, run, start = SLaid(used + stretch * blanks, height), [], x
        for atom in pieces:
            if atom.kind == "box" or (run and (atom.style != run[0].style or stretch)):
                self.close(run, start, baseline, out)
                run, start = [], x
            if atom.kind == "box" and atom.laid is not None:
                out.add(atom.laid, x, (height - atom.height) / 2)
                x += atom.width
                start = x
                continue
            run.append(atom)
            x += atom.width + (stretch if atom.kind == "space" else 0.0)
        self.close(run, start, baseline, out)
        return out

    def close(self, run: list[_SAtom], x: float, baseline: float, out: SLaid) -> None:
        """A run of one style as a text item: its glyph cell's top left at ``x`` and the baseline less the ascent,
        the gradient (``gradient-color``) as an effect [I: across the glyph cell]."""
        if not any(atom.kind == "word" for atom in run):
            return
        style = run[0].style
        _line, font_line, ascent = richstyle.line_of(style, self.m_metrics)
        drawn = STextStyle(size=style.cell, color=style.color, is_bold=style.is_bold, is_italic=style.is_italic,
                           font=style.font.name if style.font else None, family=style.font.family if style.font else None,
                           leading=font_line / style.cell if style.cell else 1.0)  # fmt: skip
        effects = {"gradient": {"color": style.gradient}} if style.gradient is not None else {}
        out.items.append(SDrawItem("text", translate(x, baseline - ascent), (sum(atom.width for atom in run), font_line),
                                   color=style.color, text="".join(atom.text for atom in run).rstrip(" "), style=drawn,
                                   effects=effects))  # fmt: skip


def _is_block(element: SElement, style: SComputed) -> bool:
    """Whether a child starts a block of its own: a block-level display, or an inline element that holds one [I]."""
    if style.is_block or style.display == "none":
        return True
    return style.display == "inline" and any(
        isinstance(child, SElement) and child.name in HOLDS_BLOCKS for child in element.children
    )


def sized_box(width: float | None, height: float | None, own: tuple[float, float]) -> tuple[float, float]:
    """A picture's size: both given, one given (the other by the picture's aspect), else its own."""
    if width and height:
        return width, height
    if width:
        return width, width * own[1] / max(1.0, own[0])
    if height:
        return height * own[0] / max(1.0, own[1]), height
    return own


def break_lines(atoms: list[_SAtom], width: float | None, advance: Advance) -> list[_SLine]:
    """Inline pieces as lines: a forced break ends one; with a ``width``, a line also ends before a word (and the
    words glued to it) or a box that would cross it, at a blank [I: the label's rule, ``linebreak``]; a word wider
    than a whole line is broken inside (``linebreak.split_word``), except at width 0 (the narrowest width)."""
    lines: list[_SLine] = []
    current: list[_SAtom] = []
    x = 0.0
    for group in _groups(atoms):
        if group[0].kind == "break":
            lines.append(_SLine(current, True))
            current, x = [], 0.0
            continue
        size = sum(atom.width for atom in group)
        if group[0].kind == "space":
            if current:
                current, x = current + group, x + size
            continue
        if width is not None and any(atom.kind != "space" for atom in current) and x + size > width:
            lines.append(_SLine(_trimmed(current), False))
            current, x = [], 0.0
        if width and size > width and len(group) == 1 and group[0].kind == "word" and not current:
            *full, last = _split_atom(group[0], width, advance)
            lines += [_SLine([piece], False) for piece in full]
            group, size = [last], last.width
        current, x = current + group, x + size
    if current or not lines:  # [I] as in HTML, a break at the very end adds no empty line
        lines.append(_SLine(current, True))
    return lines


def _groups(atoms: list[_SAtom]) -> list[list[_SAtom]]:
    """The atoms as unbreakable groups: words next to each other without a blank form one [I]."""
    out: list[list[_SAtom]] = []
    for atom in atoms:
        if out and atom.kind == "word" and out[-1][-1].kind == "word":
            out[-1].append(atom)
        else:
            out.append([atom])
    return out


def _trimmed(atoms: list[_SAtom]) -> list[_SAtom]:
    """A line without its blanks at either end (they take no room)."""
    start, end = 0, len(atoms)
    while start < end and atoms[start].kind in ("space", "break"):
        start += 1
    while end > start and atoms[end - 1].kind in ("space", "break"):
        end -= 1
    return atoms[start:end]


def _split_atom(atom: _SAtom, width: float, advance: Advance) -> list[_SAtom]:
    """A word wider than ``width`` as one atom for each of the pieces that fit (``linebreak.split_word``)."""
    parts = linebreak.split_word(atom.text, lambda text: advance(text, atom.style), width, measured.BREAK_RULES)
    return [replace(atom, text=part, width=advance(part, atom.style)) for part in parts]
