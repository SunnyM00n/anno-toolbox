"""What the Flash UI editor keeps for the next start: its game folder, build folder, export folder and text language.

They live in the Toolbox's settings, ``apps["ui"]["flash"]`` (``CKept`` over that record, ``save`` the settings' own
write); an earlier version kept them in an ini of its own, which ``suite/carry`` imports once.
"""

from __future__ import annotations

from collections.abc import Callable


class CKept:
    """The values by key, as a ``QSettings`` hands them: ``value(key, default)`` and ``setValue(key, value)``."""

    def __init__(self, values: dict, save: Callable[[], None] | None = None) -> None:
        self.m_values, self.m_save = values, save

    def value(self, key: str, default: str = "") -> str:
        held = self.m_values.get(key, default)
        return default if held is None else str(held)

    def setValue(self, key: str, value: object) -> None:
        self.m_values[key] = str(value)
        if self.m_save is not None:
            self.m_save()
