"""What a field of a 117 scene's data is: a bool, a number, a text or an enum, from the game's own class tables.

``field-types-117.json`` (``scripts/field_types117.py``, from the Lua interface) gives every data class its fields' types.
``roots_with(first_names)`` finds the class of a scene's data object, ``kind_of(roots, names)`` walks a field's names down
the classes and says how a value can carry it (``bool``, ``number``, ``string``), ``element_roots(roots, names)`` gives
the classes of the elements of a list. A field the tables do not type gives None, and the caller falls back to the names
(the preview's sample values).
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "field-types-117.json"
KINDS = {"boolean": "bool", "integer": "number", "number": "number", "string": "string", "any": "number"}
CLASS = re.compile(r"rdgs\.\w+")


@lru_cache(maxsize=1)
def types() -> dict[str, dict[str, str]]:
    """Every data class's fields by name with their types (the file's content)."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _field(root: str, name: str) -> str | None:
    """The type of field ``name`` of class ``root``; the scene's array properties carry a ``Base`` suffix the Lua field
    lacks (``GamePadBtnListBase`` is the array ``GamePadBtnList``)."""
    fields = types().get(root, {})
    return fields.get(name) or (fields.get(name.removesuffix("Base")) if name.endswith("Base") else None)


def _classes_of(type_name: str) -> list[str]:
    """The classes a field's type names: one, the members of a union, or those of an array of either."""
    return CLASS.findall(type_name)


def roots_with(first_names: set[str]) -> list[str]:
    """The class whose fields hold every one of ``first_names`` (the fewest fields wins), as a list of at most one."""
    found = [name for name, fields in types().items() if first_names <= fields.keys()] if first_names else []
    return sorted(found, key=lambda name: len(types()[name]))[:1]


def roots_most_of(first_names: set[str]) -> list[str]:
    """The one class that holds more of ``first_names`` than any other and at least two of them, as a list of at most
    one: for a scene whose data has fields the Lua interface leaves out (``roots_with`` then finds none)."""
    counts = sorted(((len(first_names & fields.keys()), name) for name, fields in types().items()), reverse=True)
    if len(counts) < 2 or counts[0][0] < 2 or counts[0][0] == counts[1][0]:
        return []
    return [counts[0][1]]


def kind_of(roots: list[str], names: tuple[str, ...]) -> str | None:
    """How a field is carried, by walking ``names`` down the classes ``roots``: ``bool``, ``number`` (integers, numbers and
    enums, which are numbers in the data) or ``string``; None where a class or a field is not in the tables or the field
    is an object."""
    current = roots
    for position, name in enumerate(names):
        stepped = [_field(root, name) for root in current]
        stepped = [item for item in stepped if item]
        if not stepped:
            return None
        if position == len(names) - 1:
            leaf = stepped[0]
            if leaf in KINDS:
                return KINDS[leaf]
            return "number" if leaf.startswith(("datasets.", "halo.")) and "[]" not in leaf else None
        current = [cls for item in stepped if "[]" not in item for cls in _classes_of(item)]
    return None


def element_roots(roots: list[str], names: tuple[str, ...]) -> list[str]:
    """The classes of the elements of the list at ``names`` below ``roots`` (an array's type names them, a union too)."""
    current = roots
    out: list[str] = []
    for position, name in enumerate(names):
        stepped = [_field(root, name) for root in current]
        stepped = [item for item in stepped if item]
        if not stepped:
            return []
        if position == len(names) - 1:
            out = [cls for item in stepped for cls in _classes_of(item)]
        current = [cls for item in stepped if "[]" not in item for cls in _classes_of(item)]
    return out
