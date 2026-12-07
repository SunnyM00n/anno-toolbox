"""2070's text markup as a tree of elements, read as tolerantly as the game reads it (docs/ui/2070/rich-text.md).

``parse(text)`` is the entry: an ``SElement`` (name "") holding text pieces and elements. Unknown names are style
names; a closing tag closes the nearest open element of its name (a stray one is dropped); what stays open ends with
the text; ``br``, ``img``, ``icon``, ``hr`` and ``col`` hold nothing. ``plain_text`` is a tree's text without its
markup.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field

VOID = frozenset({"br", "img", "icon", "hr", "col"})
_TAG = re.compile(r"<\s*(/?)\s*([A-Za-z][\w-]*)([^<>]*?)(/?)\s*>")
_ATTR = re.compile(r"([\w-]+)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)")


@dataclass
class SElement:
    """An element: its name (lower case), its attributes (names lower case) and what it holds, text and elements in
    order."""

    name: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list[SElement | str] = field(default_factory=list)

    @property
    def classes(self) -> tuple[str, ...]:
        return tuple((self.attrs.get("class") or "").lower().split())

    @property
    def step(self) -> tuple[str, tuple[str, ...]]:
        """What the sheet's selectors match: the name and the classes (``richtext.Step``)."""
        return self.name, self.classes

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, SElement):
                yield from child.walk()


def attributes(text: str) -> dict[str, str]:
    return {k.lower(): html.unescape(value.strip("\"'")) for k, value in _ATTR.findall(text)}


def parse(text: str) -> SElement:
    """A text's markup as a tree; text between tags keeps its blanks and new lines, entities resolved."""
    root = SElement("")
    stack = [root]
    for part in re.split(r"(<[^<>]*>)", text):
        if not part:
            continue
        tag = _TAG.fullmatch(part)
        if tag is None:
            stack[-1].children.append(html.unescape(part))
            continue
        closing, name, attrs, empty = tag.group(1), tag.group(2).lower(), tag.group(3), tag.group(4)
        if closing:
            index = next((k for k in range(len(stack) - 1, 0, -1) if stack[k].name == name), None)
            if index is not None:
                del stack[index:]
            continue
        element = SElement(name, attributes(attrs))
        stack[-1].children.append(element)
        if not empty and name not in VOID:
            stack.append(element)
    return root


def plain_text(element: SElement) -> str:
    """The text an element holds, a ``br`` as a new line."""
    out = []
    for child in element.children:
        if isinstance(child, str):
            out.append(child)
        elif child.name == "br":
            out.append("\n")
        else:
            out.append(plain_text(child))
    return "".join(out)
