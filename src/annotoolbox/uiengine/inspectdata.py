"""The UI editor's Inspector sections: which fields of an element stand under Layout, Appearance and Text, how each
field's value is edited, and the game's own copy of an element (what "changed" is measured against).

The field names are the ones the game's schema gives the widget instance types (docs/formats/phoenix-schema.json);
which section a name stands in is this tool's choice [I]. A field the table does not name stays in "All fields".
``section_of(name)`` and ``editor_of(field)`` are the entries; ``CGameCopies`` reads the game's files.
docs/apps/ui-editor.md, "The Inspector".
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass

from ..formats import phoenixedit, phoenixfields, phoenixread
from ..infra.i18n import N_
from ..suite.document.inspectormodel import CHOICE, NUMBER, TEXT, VECTOR, WHOLE, SEditor
from . import elements, uifiles

FIELD_KINDS = {"Image": ("IM",), "TextStyle": ("TS",), "Template": ("WI",), "LocalizedFont": ("LF",),
               "ColorPaletteAsset": ("PA",), "EffectTemplate": ("EF",), "ComponentTemplate": ("CP",),
               "WidgetType": ("BE",)}  # fmt: skip
SHOWN = 2000  # the most entries a filter lists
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
_VECTORS = {phoenixfields.VEC2: 2, phoenixfields.VEC3: 3, phoenixfields.VEC4: 4}
_WHOLE = {
    phoenixfields.U8: (0, 255),
    phoenixfields.U16: (0, 65535),
    phoenixfields.I32: (-(2**31), 2**31 - 1),
    phoenixfields.U32: (0, 2**32 - 1),
}
FLAGS = ("false", "true")  # a yes-or-no value as its row shows it
FIELD_NOTES = {  # what a value does, shown as the row's tool tip (docs/ui/117/layout.md, "AspectRatio")
    "AspectRatio": {
        0: N_("ui.note_aspect_ratio_0"),
        1: N_("ui.note_aspect_ratio_1"),
        2: N_("ui.note_aspect_ratio_2"),
        3: N_("ui.note_aspect_ratio_3"),
    }
}


def kind_of_field(name: str) -> tuple[str, ...] | None:
    """The file kinds a reference field takes (a picker lists them), None for a field that is no reference."""
    return FIELD_KINDS.get(name)


def entries(files: uifiles.CUiFiles, kinds: tuple[str, ...], text: str = "") -> list[tuple[str, str]]:
    """(title, key) of the files of `kinds` that match `text`, by title."""
    words = text.lower().split()
    out = []
    for entry in files.of_kind(*kinds):
        title = files.title(entry.key)
        if all(word in f"{title} {entry.key} {entry.path}".lower() for word in words):
            out.append((title, entry.key))
    return sorted(out, key=lambda row: row[0].lower())[:SHOWN]


def file_rows(files: uifiles.CUiFiles, kinds: tuple[str, ...], text: str = "") -> list[tuple[str, str]]:
    """The rows of a file list a person picks from: (the title, and the key after it where the title is not the key;
    the key)."""
    return [(name if name == key else f"{name}  ({key})", key) for name, key in entries(files, kinds, text)]


def section_of(name: str) -> str | None:
    """The section a field stands in by its name in the game's schema; None: only in "All fields"."""
    found = _BY_NAME.get(name)
    return found[0] if found else None


def place_of(name: str) -> int:
    """A field's place inside its section (the table's order)."""
    return _BY_NAME[name][1]


def note_of(name: str, value) -> str | None:
    """The string id of the line that says what a stored value of field ``name`` does (``FIELD_NOTES``), or None."""
    return FIELD_NOTES.get(name, {}).get(value) if isinstance(value, int) and not isinstance(value, bool) else None


def choice_text(value: int, names: dict[int, str]) -> str:
    """An enum value as its row shows it: the number, then its name where it has one."""
    return f"{value}  {names[value]}" if value in names else str(value)


def editor_of(field: phoenixfields.SField, names: dict[int, str]) -> SEditor:
    """How a plain field's value is edited: a list for a yes-or-no and for an enum whose values are named, number
    boxes for numbers and vectors, a line with a chooser for a reference the editor can list files for."""
    code = field.code
    if code == phoenixfields.BOOL:
        return SEditor(CHOICE, FLAGS)
    if names and code in (
        phoenixfields.ENUM,
        phoenixfields.U32,
        phoenixfields.U8,
        phoenixfields.U16,
        phoenixfields.I32,
    ):
        return SEditor(CHOICE, tuple(choice_text(value, names) for value in sorted(names)))
    if code == phoenixfields.FLOAT:
        return SEditor(NUMBER)
    if code in _WHOLE:
        return SEditor(WHOLE, low=_WHOLE[code][0], high=_WHOLE[code][1])
    if code in _VECTORS:
        return SEditor(VECTOR, count=_VECTORS[code])
    if code in phoenixfields.REFS:
        return SEditor(TEXT, has_chooser=bool(kind_of_field(field.name)))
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


def differs(field: phoenixfields.SField, original: dict | None) -> tuple[bool, object]:
    """Whether a stored plain field is not what the game's copy of its object holds, and the game's value (None
    where the game's copy does not store the field: there is nothing to go back to by writing a value)."""
    if original is None or not field.is_present or field.objs:
        return False, None
    theirs = phoenixfields.get(original, field.name)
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


# Typed values as text (the panels show them, a row's edit reads them back)


def show(value) -> str:
    """A value as the panels write it (and ``parse`` reads it back)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:g}"
    if isinstance(value, phoenixfields.SColor):
        return show(value.rgb)
    if isinstance(value, (tuple, list)):
        return ", ".join(show(item) for item in value)
    return str(value)


def is_color(property_type: int, value) -> bool:
    """Whether a property's row is a colour: by its declared type, or by the colour it holds."""
    return property_type == phoenixedit.PROPERTY_TYPES["color"] or (
        isinstance(value, tuple) and isinstance(value[1], phoenixfields.SColor)
    )


def parse_color(text: str) -> tuple[int, int, int]:
    """A typed colour, ``r, g, b`` with each 0 to 255; a palette entry's note after it is dropped."""
    parts = [part for part in re.split(r"[,\s]+", text.split("(")[0]) if part]
    channels = tuple(whole(part) for part in parts)
    if len(channels) != 3 or not all(0 <= channel <= 255 for channel in channels):
        raise ValueError(f"not a colour: {text}")
    return channels


def whole(text: str) -> int:
    """A whole number from text ("12", "12.0", "1e3"); ``ValueError`` for anything else, "inf" included."""
    number = float(text)
    if not math.isfinite(number):
        raise ValueError(f"not a number: {text}")
    return int(number)


def real(text: str) -> float:
    """A float32-sized real from text; ``ValueError`` for nan, inf or what float32 cannot hold (the game reads 32 bits)."""
    number = float(text or 0)
    if not math.isfinite(number) or abs(number) > phoenixfields.FLOAT32_MAX:
        raise ValueError(f"not a number the game can hold: {text}")
    return number


def parse(text: str, code: int, names: dict[int, str] | None = None):
    """A typed value from text: numbers, ``x, y, z``, true/false, a GUID (empty: none), an enum value's name."""
    text = text.strip()
    if code == phoenixfields.BOOL:
        return text.lower() in ("true", "1", "yes", "on")
    if code in (
        phoenixfields.ENUM,
        phoenixfields.U32,
        phoenixfields.U8,
        phoenixfields.U16,
        phoenixfields.I32,
        phoenixfields.I64,
        phoenixfields.U64,
        phoenixfields.KEY,
    ):
        if names:
            found = next(
                (value_code for value_code, enum_name in names.items() if enum_name.lower() == text.lower()), None
            )
            if found is not None:
                return found
        text = text.split()[0] if text else "0"
        return int(text, 16) if text.lower().startswith("0x") else whole(text)
    if code == phoenixfields.FLOAT:
        return real(text)
    if code in (phoenixfields.VEC2, phoenixfields.VEC3, phoenixfields.VEC4):
        component_count = {phoenixfields.VEC2: 2, phoenixfields.VEC3: 3, phoenixfields.VEC4: 4}[code]
        parts = [real(part) for part in re.split(r"[,\s]+", text) if part]
        return tuple((parts + [0.0] * component_count)[:component_count])
    if code == phoenixfields.U32_LIST:
        return [int(part, 16) for part in re.split(r"[,\s]+", text) if part]
    if code in phoenixfields.REFS or code == phoenixfields.ID:
        return text or None
    return text
