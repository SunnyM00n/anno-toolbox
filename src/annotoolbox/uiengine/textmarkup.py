"""A label's text as the game shows it: its text expressions ``{...}`` filled, and with ``Html`` on its markup read into
runs (bold, italic, a colour) with the pictures inside the text (``<img>``, ``<custom-entity>``).

``evaluate(text, resolve)`` fills the expressions; ``parse(text)`` reads the markup (``SMarkup``: ``plain`` is what is
measured, each inline picture one stand-in character from U+E000); ``association(root_of, group, tag)`` is the
widget a custom entity places. The markup set is docs/engine-texts.md "What a text may contain", the layout docs/ui/117/layout.md
"Fonts, as the game measures them".
"""

from __future__ import annotations

import functools
import html
import re
from collections.abc import Callable
from dataclasses import dataclass

from ..formats import phoenixedit, phoenixfields
from ..uicore.linebreak import INLINE, INLINE_MAX
from . import measured
from .measured import textrules

_TAG = re.compile(r"<\s*(/?)\s*([A-Za-z][\w-]*)((?:[^>'\"]|'[^']*'|\"[^\"]*\")*?)(/?)\s*>")
_ATTRIBUTE = re.compile(r"([\w-]+)\s*=\s*(?:'([^']*)'|\"([^\"]*)\"|([^\s'\">]+))")
_FORMAT = re.compile(r"^(.*?)\s*~\s*(\w+)\s*$", re.S)


@dataclass(frozen=True)
class SInline:
    """A picture inside a text: ``img`` (``name`` its ``src``, ``size`` from its ``width`` and ``height``) or a
    custom entity (``name`` its ``tag``, ``properties`` what its ``custom-properties`` pass to the widget it places)."""

    kind: str
    name: str
    properties: tuple[tuple[str, str], ...] = ()
    size: tuple[float, float] | None = None


@dataclass(frozen=True)
class SRun:
    """A piece of the text in one look; ``inline`` is the picture's index for an inline picture, else -1."""

    text: str
    is_bold: bool = False
    is_italic: bool = False
    color: str | None = None  # a palette colour's name or ``#RRGGBB``, as the ``<font color>`` tag gives it
    inline: int = -1


@dataclass(frozen=True)
class SMarkup:
    plain: str  # the text without its tags, line breaks as "\n", inline pictures as stand-in characters from U+E000
    runs: tuple[SRun, ...]
    inline: tuple[SInline, ...]
    unknown: tuple[str, ...] = ()  # tags outside the known set: kept as written (layout.md "Rich text")


def _attributes(text: str) -> dict[str, str]:
    return {m.group(1): next(g for g in m.groups()[1:] if g is not None) for m in _ATTRIBUTE.finditer(text)}


def _size(attributes: dict[str, str]) -> tuple[float, float] | None:
    try:
        return float(attributes["width"]), float(attributes["height"])
    except (KeyError, ValueError):
        return None


class _CReader:
    """The state of one ``parse``: the open looks, the runs and pictures so far, an entity being read."""

    def __init__(self) -> None:
        self.m_bold = self.m_italic = 0
        self.m_colors: list[str] = []
        self.m_runs: list[SRun] = []
        self.m_inline: list[SInline] = []
        self.m_unknown: list[str] = []
        self.m_entity: tuple[str, list[tuple[str, str]]] | None = None

    def text(self, text: str) -> None:
        if text and self.m_entity is None:  # what stands inside an entity is its own, not the line's
            color = self.m_colors[-1] if self.m_colors else None
            self.m_runs.append(SRun(html.unescape(text), self.m_bold > 0, self.m_italic > 0, color))

    def picture(self, inline: SInline) -> None:
        if len(self.m_inline) < INLINE_MAX:
            self.m_runs.append(SRun(chr(INLINE + len(self.m_inline)), inline=len(self.m_inline)))
            self.m_inline.append(inline)

    def tag(self, is_closing: bool, name: str, rest: str, is_empty: bool, written: str) -> None:
        name = name.lower()
        if name in ("b", "i"):
            step = -1 if is_closing else 0 if is_empty else 1
            self.m_bold, self.m_italic = (max(0, self.m_bold + step), self.m_italic) if name == "b" else (
                self.m_bold, max(0, self.m_italic + step))  # fmt: skip
        elif name == "font":
            if is_closing and self.m_colors:
                self.m_colors.pop()
            elif not is_closing and not is_empty:
                self.m_colors.append(_attributes(rest).get("color", self.m_colors[-1] if self.m_colors else ""))
        elif name == "br":
            self.m_runs.append(SRun("\n"))
        elif name == "img" and not is_closing:
            attributes = _attributes(rest)
            self.picture(SInline("img", attributes.get("src", ""), size=_size(attributes)))
        elif name == "custom-entity":
            self.entity(is_closing, rest, is_empty)
        elif name == "custom-properties" and self.m_entity is not None:
            self.m_entity[1].extend(_attributes(rest).items())
        elif name != "custom-properties":  # shown as text [M] ("<Pfeift 2205-Thema>"; any other [I])
            self.m_unknown.append(name)
            self.text(textrules.unknown_tag(written))

    def entity(self, is_closing: bool, rest: str, is_empty: bool) -> None:
        if not is_closing:
            self.m_entity = (_attributes(rest).get("tag", ""), [])
        if (is_closing or is_empty) and self.m_entity is not None:
            tag, properties = self.m_entity
            self.m_entity = None
            self.picture(SInline("entity", tag, tuple(properties)))


@functools.lru_cache(maxsize=4096)
def parse(text: str) -> SMarkup:
    """A text with ``Html`` on read into its runs and inline pictures; a text without tags is one run."""
    reader, at = _CReader(), 0
    for match in _TAG.finditer(text):
        reader.text(text[at : match.start()])
        closing, name, rest, empty = match.groups()
        reader.tag(bool(closing), name, rest, bool(empty) or rest.rstrip().endswith("/"), match.group(0))
        at = match.end()
    reader.text(text[at:])
    runs = tuple(reader.m_runs)
    return SMarkup("".join(run.text for run in runs), runs, tuple(reader.m_inline), tuple(reader.m_unknown))


measured.on_switch(parse.cache_clear)


def evaluate(text: str, resolve: Callable[[str, str], str | None]) -> str:
    """``text`` with each expression ``{expr ~Format}`` replaced by ``resolve(expr, format)`` (the format "" where the
    expression names none; a bare ``{}`` is a hole the game fills, ``resolve("", "")``). Where ``resolve`` gives
    None the expression stays as written."""
    if "{" not in text:
        return text
    out, depth, start, quote = [], 0, -1, ""
    for at, char in enumerate(text):
        if quote:
            quote = "" if char == quote else quote
        elif char in "'\"" and depth:
            quote = char
        elif char == "{":
            depth += 1
            start = at if depth == 1 else start
        elif char == "}" and depth:
            depth -= 1
            if not depth:
                match = _FORMAT.match(text[start + 1 : at])
                expression, number_format = (match.group(1), match.group(2)) if match else (text[start + 1 : at], "")
                found = resolve(expression.strip(), number_format)
                out.append(text[start : at + 1] if found is None else found)
        elif not depth:
            out.append(char)
    if depth:  # an unclosed brace: the rest stays as written
        out.append(text[start:])
    return "".join(out)


def association(root_of: Callable[[str | None], dict | None], group: str | None, tag: str) -> dict | None:
    """The widget instance a custom entity ``tag`` places: the label's ``LoadableAssetGroup`` lists one per tag
    (``Associations``); None where the label names no group or the group no such tag."""
    library = root_of(group) if group else None
    for entry in phoenixedit.objects(library, "Associations") if library is not None else []:
        if phoenixfields.get(entry, "Tag") == tag:
            instances = phoenixedit.objects(entry, "WidgetInstance")
            return instances[0] if instances else None
    return None
