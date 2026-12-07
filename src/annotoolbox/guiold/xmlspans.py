"""A game's XML file as text with the place of every element, edited by replacing text only: the bytes outside an edit
stay as they were (encoding, byte order mark, line ends, indentation, CDATA, order).

``CXmlText(data)`` is the entry: ``root`` and each ``SSpan`` give the element's offsets, ``set_text``, ``insert_before``
and ``append_child`` queue the changes, ``result`` applies them and gives the bytes. ``render_element`` writes a new
element in the file's own style. The writer is ``guiwrite2070`` (docs/ui/old-gui-writer.md, section 2.2).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from .gui2070 import CGuiFileError

_NAME = re.compile(r"[^\s/>]+")
BOM = b"\xef\xbb\xbf"


@dataclass(eq=False)
class SSpan:
    """One element: ``start`` is its ``<``, ``open_end`` the end of its start tag, ``close_start`` the ``</`` of its end
    tag (``end`` for ``<X/>``) and ``end`` the end of the element, all offsets into the file's text."""

    tag: str
    start: int
    open_end: int
    close_start: int
    end: int
    is_self_closing: bool
    parent: SSpan | None = None
    children: list[SSpan] = field(default_factory=list)

    def child(self, tag: str) -> SSpan | None:
        return next((span for span in self.children if span.tag == tag), None)


def _after_tag(text: str, start: int) -> int:
    """The offset after the ``>`` that ends the tag opened at ``start`` (a ``>`` inside quotes does not)."""
    quote = ""
    for index in range(start, len(text)):
        char = text[index]
        if quote:
            quote = "" if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char == ">":
            return index + 1
    raise CGuiFileError(f"xml: a tag at {start} is not closed")


def _skip(text: str, pos: int) -> int | None:
    """The end of a comment, CDATA section or declaration at ``pos``, None when ``pos`` starts none of them."""
    for opening, closing in (("<!--", "-->"), ("<![CDATA[", "]]>"), ("<?", "?>")):
        if text.startswith(opening, pos):
            found = text.find(closing, pos + len(opening))
            if found < 0:
                raise CGuiFileError(f"xml: {opening} at {pos} is not closed")
            return found + len(closing)
    return None


def parse_spans(text: str) -> SSpan:
    """The root element of ``text`` with every element's offsets; ``CGuiFileError`` for text that is not well-formed."""
    stack: list[SSpan] = []
    root: SSpan | None = None
    pos = 0
    while True:
        pos = text.find("<", pos)
        if pos < 0:
            break
        skipped = _skip(text, pos)
        if skipped is not None:
            pos = skipped
            continue
        if text.startswith("</", pos):
            tag_end = _after_tag(text, pos)
            name = text[pos + 2 : tag_end - 1].strip()
            if not stack or stack[-1].tag != name:
                raise CGuiFileError(f"xml: </{name}> at {pos} closes nothing open")
            span = stack.pop()
            span.close_start, span.end = pos, tag_end
            pos = tag_end
            continue
        tag_end = _after_tag(text, pos)
        match = _NAME.match(text, pos + 1)
        if match is None:
            raise CGuiFileError(f"xml: a tag without a name at {pos}")
        is_self_closing = text[tag_end - 2] == "/"
        span = SSpan(match.group(), pos, tag_end, tag_end, tag_end, is_self_closing, stack[-1] if stack else None)
        if stack:
            stack[-1].children.append(span)
        elif root is not None:
            raise CGuiFileError(f"xml: a second root element at {pos}")
        else:
            root = span
        if not is_self_closing:
            stack.append(span)
        pos = tag_end
    if root is None or stack:
        raise CGuiFileError("xml: no root element, or an element is not closed")
    return root


def escape(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cdata(value: str) -> str:
    """``value`` as a CDATA section (a ``]]>`` inside is split across two)."""
    return "<![CDATA[" + value.replace("]]>", "]]]]><![CDATA[>") + "]]>"


class CXmlText:
    """A file's text with its elements located, and the edits queued on it (applied together by ``result``)."""

    def __init__(self, data: bytes) -> None:
        self.m_has_bom = data.startswith(BOM)
        body = data[len(BOM) :] if self.m_has_bom else data
        try:
            self.m_codec = "utf-8"
            self.m_text = body.decode("utf-8")
        except UnicodeDecodeError:
            self.m_codec = "latin-1"
            self.m_text = body.decode("latin-1")
        self.m_root = parse_spans(self.m_text)
        self.m_eol = "\r\n" if "\r\n" in self.m_text else "\n"
        self.m_unit = self._indent_unit()
        self._m_edits: list[tuple[int, int, str]] = []

    def _indent_unit(self) -> str:
        """The indentation one level adds: the first child's, else two spaces (the games' files use two)."""
        for span in self.m_root.children:
            indent = self.indent_of(span)
            if indent is not None and indent.strip() == "":
                return indent[len(self.indent_of(self.m_root) or "") :] or "  "
        return "  "

    def line_start(self, pos: int) -> int:
        return self.m_text.rfind("\n", 0, pos) + 1

    def indent_of(self, span: SSpan) -> str | None:
        """The whitespace before ``span`` on its line; None when something else stands before it."""
        before = self.m_text[self.line_start(span.start) : span.start]
        return before if before.strip() == "" else None

    def text_of(self, span: SSpan) -> str:
        """An element's text as the XML reader gives it (entities and CDATA resolved, line ends as ``\\n``)."""
        if span.is_self_closing:
            return ""
        inner = self.m_text[span.open_end : span.close_start]
        try:
            return ET.fromstring(f"<x>{inner}</x>").text or ""
        except ET.ParseError as error:
            raise CGuiFileError(f"xml: <{span.tag}> at {span.start}: {error}") from error

    def set_text(self, span: SSpan, value: str, *, is_cdata: bool = False) -> None:
        """Replace a leaf element's text; ``<X/>`` becomes ``<X>value</X>``."""
        if span.children:
            raise CGuiFileError(f"<{span.tag}> holds elements, not text")
        body = (cdata(value.replace("\n", self.m_eol)) if is_cdata else escape(value)) if value else ""
        if span.is_self_closing:
            opening = self.m_text[span.start : span.end].rstrip("/>").rstrip()
            self._m_edits.append((span.start, span.end, f"{opening}>{body}</{span.tag}>"))
        else:
            self._m_edits.append((span.open_end, span.close_start, body))

    def insert_before(self, ref: SSpan, lines: list[str]) -> None:
        """Insert elements (``lines`` as ``render_element`` gives them, one level in) before ``ref``, on its indent."""
        indent = self.indent_of(ref)
        if indent is None:
            raise CGuiFileError(f"<{ref.tag}> at {ref.start} shares its line, so nothing is placed before it")
        block = self._block(indent, lines)
        self._m_edits.append((self.line_start(ref.start), self.line_start(ref.start), block))

    def _block(self, indent: str, lines: list[str]) -> str:
        """``lines`` on ``indent`` with the file's line ends; a line's own ``\\n`` (a script's) is not indented."""
        return "".join(indent + line.replace("\n", self.m_eol) + self.m_eol for line in lines)

    def append_child(self, parent: SSpan, lines: list[str]) -> None:
        """Insert elements as the last children of ``parent`` (a ``<X/>`` or an inline one is opened out first)."""
        parent_indent = self.indent_of(parent)
        if parent.is_self_closing:
            opening = self.m_text[parent.start : parent.end].rstrip("/>").rstrip()
            block = self._block((parent_indent or "") + self.m_unit, lines)
            closing = f"{parent_indent or ''}</{parent.tag}>"
            self._m_edits.append((parent.start, parent.end, f"{opening}>{self.m_eol}{block}{closing}"))
            return
        close_indent = self.m_text[self.line_start(parent.close_start) : parent.close_start]
        if close_indent.strip() != "":
            raise CGuiFileError(f"<{parent.tag}> at {parent.start} ends on a line with content: nothing is appended")
        indent = (self.indent_of(parent.children[-1]) if parent.children else None) or close_indent + self.m_unit
        block = self._block(indent, lines)
        self._m_edits.append((self.line_start(parent.close_start), self.line_start(parent.close_start), block))

    def result(self) -> bytes:
        """The file with the queued edits applied; an unedited file gives its own bytes. Overlapping edits raise."""
        text, last = [], 0
        for _, (start, end, new) in sorted(enumerate(self._m_edits), key=lambda item: (item[1][0], item[0])):
            if start < last:
                raise CGuiFileError(f"two edits meet at {start}")
            text.append(self.m_text[last:start] + new)
            last = end
        text.append(self.m_text[last:])
        try:
            data = "".join(text).encode(self.m_codec)
        except UnicodeEncodeError as error:  # a latin-1 file given a character it cannot hold
            raise CGuiFileError(f"the file's {self.m_codec} text cannot hold {error.object[error.start]!r}") from error
        return BOM + data if self.m_has_bom else data

    def has_edits(self) -> bool:
        return bool(self._m_edits)


def render_element(tag: str, value: object, unit: str = "  ", *, level: int = 0) -> list[str]:
    """A new element as lines: a text for a string, children for a dict (``{}`` and ``""`` give ``<TAG/>``)."""
    pad = unit * level
    if isinstance(value, dict) and value:
        lines = [f"{pad}<{tag}>"]
        for name, inner in value.items():
            lines += render_element(name, inner, unit, level=level + 1)
        return [*lines, f"{pad}</{tag}>"]
    if isinstance(value, str) and value:
        return [f"{pad}<{tag}>{escape(value)}</{tag}>"]
    return [f"{pad}<{tag}/>"]
