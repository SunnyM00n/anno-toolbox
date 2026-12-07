"""117's infotip definitions (``data/infotips/export.bin``) as the preview reads them: each tip's elements with their
texts, loca ids and nesting, a template element's reference.

``read(data)`` decodes the file (raising ``CInfotipError``); ``definitions(files)`` reads it once per game and keeps it
(``reset`` empties the keep). ``infotips`` builds a card from a definition; docs/ui/117/tooltips.md "The infotip in the
preview".
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass

from ..formats import filedb

PATH = "data/infotips/export.bin"
# an InfoElement's ElementType, by its value
ELEMENT_NAMES = (
    "Root", "Headline", "HeadlineWithSubline", "HeadlineItem", "HeadlineColor", "Subheader", "Paragraph",
    "ParagraphMain", "ParagraphFluff", "TextValue", "TextValueMain", "Shortcut", "Subline", "Image", "ProgressBar",
    "SeparatorLine", "SeparatorLineCenter", "SeparatorSpace", "List", "Grid", "GridElement", "Section", "Frame",
    "Container", "Template", "Tooltip",
)  # fmt: skip
TEXT_PARTS = ("Text", "SubText", "Value")


class CInfotipError(ValueError):
    """An infotip file that is no FileDB document or whose tips do not read."""


@dataclass(frozen=True)
class SInfoElement:
    """One element of a tip: its kind (``ELEMENT_NAMES``), the loca id and the literal text of each of its texts
    (a literal text holds ``{script expressions}``), the tip a ``Template`` element includes and the elements inside."""

    kind: str
    text: str = ""
    text_id: int = 0
    subtext: str = ""
    value: str = ""
    value_id: int = 0
    template: int = 0
    children: tuple[SInfoElement, ...] = ()
    is_conditional: bool = False  # a ``VisibilityElement`` that is a condition or a group: the game may drop it


@dataclass(frozen=True)
class STipDefinition:
    guid: int
    elements: tuple[SInfoElement, ...]


def read(data: bytes) -> dict[int, STipDefinition]:
    """The tips (and templates) of an ``export.bin`` by their ``Guid``."""
    try:
        tips = [_tip(tag) for tag in filedb.read(data).findall("InfoTipData")]
    except (filedb.CFileDBError, ValueError, IndexError) as error:
        raise CInfotipError(f"{PATH}: {error}") from error
    if not tips:  # a cut-short file reads as an empty document: say so rather than show no tip
        raise CInfotipError(f"{PATH}: holds no tip")
    return {tip.guid: tip for tip in tips}


def _tip(tag: filedb.STag) -> STipDefinition:
    return STipDefinition(_number(tag, "Guid"), tuple(_element(child) for child in tag.findall("InfoElement")))


def _element(tag: filedb.STag) -> SInfoElement:
    parts = {name: tag.find(name) for name in TEXT_PARTS}
    texts = {name: _text(part) for name, part in parts.items()}
    ids = {name: _signed(part, "TextId") for name, part in parts.items()}
    kind = _number(tag, "ElementType")
    visibility = tag.find("VisibilityElement")  # most are an empty group; a condition or a group with members gates
    is_conditional = isinstance(visibility, filedb.STag) and (
        visibility.find("VisibilityElement") is not None or visibility.find("Condition") is not None
    )
    return SInfoElement(
        ELEMENT_NAMES[kind] if kind < len(ELEMENT_NAMES) else "",  # a kind this table lacks is none of the known ones
        texts["Text"], ids["Text"], texts["SubText"], texts["Value"], ids["Value"],
        _number(tag, "TemplateGUID"), tuple(_element(child) for child in tag.findall("InfoElement")), is_conditional,
    )  # fmt: skip


def _attribute(tag, name: str) -> bytes:
    found = tag.find(name) if tag is not None else None
    return found.data if isinstance(found, filedb.SAttrib) else b""


def _number(tag, name: str) -> int:
    found = tag.find(name) if tag is not None else None
    return found.u32() if isinstance(found, filedb.SAttrib) else 0  # a short value raises ``CFileDBError``


def _signed(tag, name: str) -> int:
    return int.from_bytes(_attribute(tag, name)[:8], "little", signed=True)


def _text(tag) -> str:
    return _attribute(tag, "Text").decode("utf-8", "replace").strip("\0")


_g_kept: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # files -> its definitions, bounded by the files'


def reset() -> None:
    """Forget the definitions kept for every game (a test or another install)."""
    _g_kept.clear()


def definitions(files) -> dict[int, STipDefinition]:
    """The game's tips by ``Guid`` (``files``: ``uifiles.CUiFiles``), read once; empty where the game has none or its
    file does not read."""
    if files not in _g_kept:
        tree = getattr(files, "m_tree", None)
        try:
            _g_kept[files] = read(tree.read(PATH)) if tree is not None and tree.exists(PATH) else {}
        except (CInfotipError, OSError):
            _g_kept[files] = {}
    return _g_kept[files]
