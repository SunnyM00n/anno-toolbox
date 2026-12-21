"""The text tags a game's data lists: the names its texts may hold in square brackets, and the colour names a
``[GUI_COLOR <name>]`` may give (no Qt).

``read(data)`` reads a game's data set file (Anno 2205: ``data/config/game/datasets.xml``, the group ``TextTags``
with its data set ``Tags``, and the data set ``GUIColors``) into an ``STextTags``; a file without them gives an empty
one, which checks nothing. docs/formats/anno2205-ui-format.md, "Text tags (placeholders)".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

GROUP, COLORS, COLOR_TAG = "TextTags", "GUIColors", "GUI_COLOR"
_GROUP = re.compile(rf"<Group>\s*<Name>{GROUP}</Name>(.*?)</Group>", re.S)
_COLORS = re.compile(rf"<DataSet>\s*<Name>{COLORS}</Name>(.*?)</DataSet>", re.S)
_ITEM = re.compile(r"<Item>\s*<Name>([^<]+)</Name>(?:\s*<Description>(.*?)</Description>)?", re.S)
_ENTITIES = (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&amp;", "&"))


@dataclass(frozen=True)
class STextTags:
    """A game's tag names with what the game says of each (may be empty), and its colour names."""

    names: dict[str, str] = field(default_factory=dict)
    colors: tuple[str, ...] = ()

    @property
    def known(self) -> frozenset[str] | None:
        """The names a tag may have; None where the game lists none (nothing is unknown then)."""
        return frozenset(self.names) if self.names else None

    @property
    def arguments(self) -> dict[str, frozenset[str]]:
        """The words a tag's argument may be, for the tags that take a name of a data set."""
        return {COLOR_TAG: frozenset(self.colors)} if self.colors else {}


def _plain(text: str) -> str:
    for entity, character in _ENTITIES:
        text = text.replace(entity, character)
    return " ".join(text.split())


def read(data: bytes) -> STextTags:
    """The tags and colour names of a data set file; empty where the file has no such group (or is no such file)."""
    text = data.decode("utf-8", "replace")
    group = _GROUP.search(text)
    names = {name.strip(): _plain(description) for name, description in _ITEM.findall(group.group(1))} if group else {}
    colors = _COLORS.search(text)
    listed = tuple(name.strip() for name, _ in _ITEM.findall(colors.group(1))) if colors else ()
    return STextTags(names, listed)
