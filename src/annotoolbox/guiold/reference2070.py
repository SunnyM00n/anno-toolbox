"""The reference sheet of the 2070 interface: what the running game showed of each dialog, the same in every reading.

``shipped()`` is the file ``data/ui-reference-2070.json`` (None where it is missing); ``parse`` and ``read`` open another
one. ``CReference.tree(dialog, size)`` gives a dialog's windows by name path with the keys of ``KEYS``: a value the
readings did not agree on is ``VARYING``, never a single value. The fill plans read it through
``fillplans.referenceplan2070`` (docs/ui/2070/reference-sheet.md).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data" / "ui-reference-2070.json"
FORMAT = 1
DEFAULT_SIZE = "1920x1080"  # the screen most readings were taken at
VARYING = "~"
# a window record's keys: state (0 hidden, 1 shown), extent and drawn rectangle (left, top, right, bottom), scale
# when it is not 1, toggled, the card layout's active page, scroll (across, down), the kind of text, a window the
# game places itself, the readings that hold it where not every reading of the dialog does, and its children
KEYS = ("s", "x", "d", "c", "g", "a", "h", "t", "m", "n", "k", "o")


class CReferenceError(ValueError):
    """The file is not a reference sheet of this format."""


class CReference:
    """A sheet's dialogs: ``tree`` for a dialog's windows, ``readings_of`` for how many readings held it."""

    def __init__(self, data: dict) -> None:
        self.m_data = data
        self.m_dialogs: dict[str, dict] = {name.upper(): entry for name, entry in data["dialogs"].items()}

    @property
    def build(self) -> str:
        return str(self.m_data.get("build") or "")

    @property
    def dates(self) -> list[str]:
        return [str(day) for day in self.m_data.get("dates") or []]

    @property
    def counts(self) -> dict:
        return dict(self.m_data.get("counts") or {})

    def dialogs(self) -> list[str]:
        """The dialogs the sheet holds, upper case."""
        return sorted(self.m_dialogs)

    def readings_of(self, dialog: str, size: str = DEFAULT_SIZE) -> int:
        """How many readings held ``dialog`` at the screen size ``size`` (0: none)."""
        entry = self.m_dialogs.get(dialog.upper())
        return int(entry["readings"].get(size, 0)) if entry else 0

    def holds(self, dialog: str) -> bool:
        """Whether the sheet holds any reading of ``dialog``."""
        return dialog.upper() in self.m_dialogs

    def sizes_of(self, dialog: str) -> list[str]:
        """The screen sizes the sheet holds readings of ``dialog`` at, the default size first (none: an empty list)."""
        entry = self.m_dialogs.get(dialog.upper())
        readings = entry["readings"] if entry else {}
        return sorted(readings, key=lambda size: (size != DEFAULT_SIZE, size))

    def main_size(self, dialog: str) -> str:
        """The screen size the sheet holds most readings of ``dialog`` at (a tie: the default size, then the name):
        the best evidence of its state at rest. ``DEFAULT_SIZE`` for a dialog the sheet does not hold."""
        entry = self.m_dialogs.get(dialog.upper())
        readings = entry["readings"] if entry else {}
        return min(readings, key=lambda size: (-int(readings[size]), size != DEFAULT_SIZE, size), default=DEFAULT_SIZE)

    def tree(self, dialog: str, size: str = DEFAULT_SIZE) -> dict[str, dict]:
        """The windows of ``dialog`` at ``size`` (the sheet's first size where it has none for that one): the root by
        its name path part (``NAME#1``) with its record; empty for a dialog the sheet does not hold."""
        entry = self.m_dialogs.get(dialog.upper())
        if not entry:
            return {}
        sizes = entry["sizes"]
        found = sizes.get(size)
        if found is None:
            found = next(iter(sizes.values()), {})
        if "same" in found:
            found = sizes.get(found["same"], {})
        return found


def parse(text: str) -> CReference:
    """A sheet from its text; ``CReferenceError`` for anything that is not one."""
    try:
        data = json.loads(text)
    except ValueError as error:
        raise CReferenceError(f"not JSON: {error}") from error
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise CReferenceError("not a reference sheet of format 1")
    dialogs = data.get("dialogs")
    if not isinstance(dialogs, dict) or not all(
        isinstance(entry, dict) and isinstance(entry.get("sizes"), dict) and isinstance(entry.get("readings"), dict)
        for entry in dialogs.values()
    ):
        raise CReferenceError("the dialogs are not an object of dialogs with sizes and readings")
    return CReference(data)


def read(path: Path) -> CReference:
    """A sheet from a file; ``CReferenceError`` where it cannot be read or is none."""
    try:
        return parse(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as error:
        raise CReferenceError(f"{path}: {error}") from error


@lru_cache(maxsize=1)
def shipped() -> CReference | None:
    """The shipped file, None where it is missing or not a sheet."""
    try:
        return read(DATA)
    except CReferenceError:
        return None
