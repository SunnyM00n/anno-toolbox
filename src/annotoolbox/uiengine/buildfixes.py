"""The fixes of the build rules: each edits a decoded file's root in place, so the editor makes one undo step of it.

A fix is ``SFix(label, apply)``; ``apply(root)`` changes the tree and returns nothing. The rules (``buildrules``) attach
one to a finding where the file alone says what the right value is.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..formats import phoenixedit

BINDINGS = "a4336119"
INPUT_COUNT = "570c3823"
COUNT = "DynamicBindingCount"
IS_DYNAMIC = "IsDynamic"


@dataclass(frozen=True)
class SFix:
    """What a person can accept for a finding: its label and the edit of the file's root."""

    label: str
    apply: Callable[[dict], None] = field(compare=False)


def is_flagged(binding: dict) -> bool:
    """Whether the binding carries ``IsDynamic``."""
    entry = phoenixedit.get_entry(binding, IS_DYNAMIC)
    return bool(entry) and entry["raw"][:1] == b"\x01"


def flagged_count(root: dict) -> int:
    """How many bindings of the file are flagged ``IsDynamic``."""
    return sum(1 for binding in phoenixedit.objects(root, BINDINGS) if is_flagged(binding))


def stored_count(root: dict) -> int:
    """The root's ``DynamicBindingCount`` (0 where it is not stored)."""
    entry = phoenixedit.get_entry(root, COUNT)
    return int.from_bytes(entry["raw"][:4], "little") if entry is not None and "raw" in entry else 0


def set_dynamic_count(root: dict) -> None:
    """Make ``DynamicBindingCount`` the number of flagged bindings."""
    if phoenixedit.has_field(root, COUNT):
        phoenixedit.set_field(root, COUNT, flagged_count(root))


def flag_bindings(root: dict, numbers: tuple[int, ...]) -> None:
    """Flag the bindings ``numbers`` as ``IsDynamic`` and bring the count to the flagged ones."""
    bindings = phoenixedit.objects(root, BINDINGS)
    for number in numbers:
        if phoenixedit.has_field(bindings[number], IS_DYNAMIC):
            phoenixedit.set_field(bindings[number], IS_DYNAMIC, True)
    set_dynamic_count(root)


def set_input_count(root: dict, number: int, count: int) -> None:
    """Store ``count`` as the input count of the operator of binding ``number``."""
    (operator,) = phoenixedit.objects(phoenixedit.objects(root, BINDINGS)[number], "ConverterInstance")[:1]
    if phoenixedit.has_field(operator, INPUT_COUNT):
        phoenixedit.set_field(operator, INPUT_COUNT, count)


def set_enum_asset(root: dict, constant: int, asset: bytes) -> None:
    """Name ``asset`` (16 bytes) as the enum of the constant number ``constant``."""
    node = phoenixedit.objects(root, "8e4aa971")[constant]
    phoenixedit.set_raw(node, "EnumAssetId", bytes(asset))
