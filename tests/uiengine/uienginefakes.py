"""Stand-ins for the engine core's tests: a built operator probe (its widget file stands in for a shipped file whose
bindings run between its own properties) and glyph data with a kerning pair patched in."""

from __future__ import annotations

import json
import struct
import uuid

from tests.ui.uifakes import SCHEMA
from tests.ui.uifakes import UI_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS

from annotoolbox.formats import phoenix, phoenixedit, phoenixread, phoenixwrite, slugread, slugwrite
from annotoolbox.uiengine import bindings
from annotoolbox.uiengine import fields


def uids_of(root: dict) -> dict[str, int]:
    """Each custom property's UniqueId by name."""
    return {
        phoenixedit.object_name(prop): int(fields.get(prop, "UniqueId")) for prop in bindings.custom_properties(root)
    }


def kerned(data: bytes, left: str, right: str, amount_em: float) -> bytes:
    """Glyph data ``data`` with one kerning pair: ``right`` after ``left`` moves by ``amount_em`` (the font's kerning
    table appended, ``right``'s glyph record pointing at its one entry)."""
    font = slugread.read(data)
    first, second = slugread.glyph_of(font, ord(left)), slugread.glyph_of(font, ord(right))
    patched = bytearray(data + bytes(-len(data) % 8))
    struct.pack_into("<i", patched, slugwrite.HEADER + 4 * 14, len(patched) - slugwrite.HEADER)  # the kerning table
    patched += struct.pack("<If", first, amount_em)
    record = slugwrite.HEADER + font.words[6] + slugwrite.GLYPH_RECORD * second
    struct.pack_into("<I", patched, record + 100, 1 << 20)  # one pair from the table's start
    return bytes(patched)


def bound_value(path: list[int], code: int, value) -> dict:
    """A property value set on an instance: the property's path of ids, the boxed type and the value."""
    node = phoenixedit.new_object(SCHEMA, "2df5f3e4", versions=UIEDIT_VERSIONS)
    phoenixedit.set_field(node, "PropertyIdPath", path)
    phoenixedit.set_raw(node, "Value", phoenix.boxed(code, value))
    return node


