"""The UI editor's Inspector sections: which fields of an element stand under Layout, Appearance and Text, how each
field's value is edited, and the game's own copy of an element (what "changed" is measured against).

The field names are the ones the game's schema gives the widget instance types (docs/formats/phoenix-schema.json);
which section a name stands in is this tool's choice [I]. A field the table does not name stays in "All fields".
``section_of(name)`` and ``editor_of(field)`` are the entries; ``CGameCopies`` reads the game's files.
docs/apps/ui-editor.md, "The Inspector".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..formats import phoenixread
from ..suite.inspectorkit import CHOICE, NUMBER, TEXT, VECTOR, WHOLE, SEditor
from ..uiengine import elements, fields
from . import pickers

LAYOUT, VISIBILITY, APPEARANCE, TEXT_SECTION = "layout", "visibility", "appearance", "text"
SECTIONS = {
    LAYOUT: ("Position", "Size", "RotationAngle", "AnchorPoint", "XRepositioning", "YRepositioning",
             "WidthResizing", "HeightResizing", "AspectRatio", "PivotPoint", "ConsiderSize", "ZIndex"),
    VISIBILITY: ("Visible", "IsHidden", "AlphaTint", "Scale"),
    APPEARANCE: ("Image", "DynamicImageId", "VectorShape", "Video", "DynamicVideoId", "ColorTint",
                 "BlendingMode", "Masked", "MaskMode", "FillMode", "TextureFiltering", "TextureAddressingMode",
                 "UVOffset", "UVScale", "UVRotation"),
    TEXT_SECTION: ("LocalizationId", "Text", "TextStyle", "AlignmentX", "AlignmentY", "Html", "LineSpacing",
                   "LetterSpacing", "HorizontalOverflow", "HorizontalSizing", "VerticalOverflow", "VerticalSizing",
                   "TextSizingFactor", "AllowResize", "MaxCharCountPerLine", "MaxLineCount"),
}  # fmt: skip
_BY_NAME = {name: (section, place) for section, names in SECTIONS.items() for place, name in enumerate(names)}
_VECTORS = {fields.VEC2: 2, fields.VEC3: 3, fields.VEC4: 4}
_WHOLE = {fields.U8: (0, 255), fields.U16: (0, 65535), fields.I32: (-(2**31), 2**31 - 1), fields.U32: (0, 2**32 - 1)}
FLAGS = ("false", "true")  # a yes-or-no value as its row shows it


def section_of(name: str) -> str | None:
    """The section a field stands in by its name in the game's schema; None: only in "All fields"."""
    found = _BY_NAME.get(name)
    return found[0] if found else None


def place_of(name: str) -> int:
    """A field's place inside its section (the table's order)."""
    return _BY_NAME[name][1]


def choice_text(value: int, names: dict[int, str]) -> str:
    """An enum value as its row shows it: the number, then its name where it has one."""
    return f"{value}  {names[value]}" if value in names else str(value)


def editor_of(field: fields.SField, names: dict[int, str]) -> SEditor:
    """How a plain field's value is edited: a list for a yes-or-no and for an enum whose values are named, number
    boxes for numbers and vectors, a line with a chooser for a reference the editor can list files for."""
    code = field.code
    if code == fields.BOOL:
        return SEditor(CHOICE, FLAGS)
    if names and code in (fields.ENUM, fields.U32, fields.U8, fields.U16, fields.I32):
        return SEditor(CHOICE, tuple(choice_text(value, names) for value in sorted(names)))
    if code == fields.FLOAT:
        return SEditor(NUMBER)
    if code in _WHOLE:
        return SEditor(WHOLE, low=_WHOLE[code][0], high=_WHOLE[code][1])
    if code in _VECTORS:
        return SEditor(VECTOR, count=_VECTORS[code])
    if code in fields.REFS:
        return SEditor(TEXT, has_chooser=bool(pickers.kind_of_field(field.name)))
    return SEditor(TEXT)


@dataclass(frozen=True)
class SLine:
    """A read-only line of the Inspector: its label, its text, the evidence mark of what it states ("": none), a
    tool tip, and what the row's last column offers (``action``: its text, ``run``: what a click on it does)."""

    label: str
    text: str
    mark: str = ""
    tip: str = ""
    action: str = ""
    run: Callable[[], None] | None = None


COLOUR = SEditor(TEXT, has_chooser=True)  # "r, g, b" with the colour dialog behind the button


def differs(field: fields.SField, original: dict | None) -> tuple[bool, object]:
    """Whether a stored plain field is not what the game's copy of its object holds, and the game's value (None
    where the game's copy does not store the field: there is nothing to go back to by writing a value)."""
    if original is None or not field.is_present or field.objs:
        return False, None
    theirs = fields.get(original, field.name)
    return theirs != field.value, theirs


class CGameCopies:
    """The game's own copies of the files (a project's copy and open edits left out), decoded once each, for the
    Inspector's "changed" mark."""

    def __init__(self, files) -> None:
        self.m_files = files
        self.m_tops: dict[str, elements.SElement | None] = {}
        self.m_asked: set[str] = set()  # the files a reader was started for (the window's)

    def top(self, key: str) -> elements.SElement | None:
        """The element tree of the game's copy of ``key``; None for a file only the project has, or one that does
        not decode."""
        if key not in self.m_tops:
            entry = self.m_files.m_entries.get(key)
            found = None
            if entry is not None and self.m_files.m_tree.exists(entry.path):
                try:
                    found = elements.tree(
                        phoenixread.load(self.m_files.m_tree.read(entry.path), self.m_files.m_schema).m_root
                    )
                except (ValueError, EOFError, KeyError, IndexError, OSError):
                    found = None
            self.m_tops[key] = found
        return self.m_tops[key]

    def node(self, key: str, element: elements.SElement | None) -> dict | None:
        """The game's copy of an element of ``key`` (by its GUID; None for the file itself: its root)."""
        top = self.top(key)
        if top is None:
            return None
        if element is None or element.kind == "template":
            return top.node
        found = elements.by_guid(top, element.guid) if element.guid else None
        return found.node if found is not None else None
