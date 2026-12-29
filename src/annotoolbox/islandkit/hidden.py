"""What an island view hides: single entries, whole models, categories, foliage. Taken out of the view only, never of
the edit file. The entries are ``editsession.SEntry``."""

from __future__ import annotations

from .editsession import SEntry, group_key, is_foliage, type_of


class CHidden:
    """What the view hides (never the edit file): single entries, whole models, categories, foliage."""

    def __init__(self) -> None:
        self.m_entries: set = set()
        self.m_groups: set[str] = set()
        self.m_types: set[str] = set()
        self.m_is_foliage_hidden = False

    def hides(self, entry: SEntry) -> bool:
        return (
            entry in self.m_entries
            or group_key(entry.base) in self.m_groups
            or type_of(entry.base) in self.m_types
            or (self.m_is_foliage_hidden and is_foliage(entry.base))
        )

    def count(self) -> int:
        return len(self.m_entries) + len(self.m_groups) + len(self.m_types) + int(self.m_is_foliage_hidden)

    def clear(self) -> None:
        self.m_entries.clear()
        self.m_groups.clear()
        self.m_types.clear()
        self.m_is_foliage_hidden = False

    def apply(self, entries) -> set:
        """Set each entry's ``hidden``; returns those that changed."""
        changed = set()
        for entry in entries:
            hidden = self.hides(entry)
            if hidden != entry.is_hidden:
                entry.is_hidden = hidden
                changed.add(entry)
        return changed
