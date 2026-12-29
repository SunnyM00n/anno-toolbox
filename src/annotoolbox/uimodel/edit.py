"""The edits the tools ask of a UI source: what an edit is and which ones a source supports.

A source declares its ``EEditOp`` set (``IUiDocument.capabilities``) and the shell offers only those; ``apply`` turns an
``SEdit`` into a command for the one undo stack (``suite.document.undo``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum


class EEditOp(StrEnum):
    """The kinds of edit."""

    SET_PROPERTY = "set_property"
    MOVE = "move"
    RESIZE = "resize"
    REORDER = "reorder"
    ADD = "add"
    REMOVE = "remove"
    RENAME = "rename"
    BIND = "bind"
    SET_KEY = "set_key"


@dataclass(frozen=True)
class SEdit:
    """One edit: the element it is on and what it carries.

    ``key`` names the property, track or palette entry; ``value`` is the new value (a move's new position, a resize's size, a
    rename's name, a key's value); ``index`` is a position among siblings or the time of a key; ``target_id`` is the
    parent an added or moved element goes under."""

    op: EEditOp
    node_id: str = ""
    key: str = ""
    value: object = None
    index: float = -1
    target_id: str = ""

    def numbers(self, count: int) -> tuple[float, ...]:
        """``value`` as ``count`` numbers (a position, a size); ``ValueError`` where it is not that."""
        found = self.value
        if (
            not isinstance(found, (tuple, list))
            or len(found) != count
            or not all(isinstance(part, (int, float)) and not isinstance(part, bool) for part in found)
        ):
            raise ValueError(f"{self.op.value}: {count} numbers are expected")
        return tuple(float(part) for part in found)


PASTE_OFFSET = 10.0  # a pasted copy stands this far right and down of its original [I]


def step_index(count: int, at: int | None, by: int) -> int | None:
    """The place among ``count`` siblings that Tab (``by`` 1) or Shift+Tab (-1) goes to from place ``at``, round the
    ends; with no place selected, the first (1) or the last (-1). None where there are no siblings."""
    if count <= 0:
        return None
    if at is None:
        return 0 if by > 0 else count - 1
    return (at + by) % count


def shifted(position: Sequence[float], dx: float, dy: float) -> tuple[float, float, float]:
    """A position ``(x, y, z)`` moved by ``dx`` and ``dy``."""
    x, y, z = position
    return (x + dx, y + dy, z)
