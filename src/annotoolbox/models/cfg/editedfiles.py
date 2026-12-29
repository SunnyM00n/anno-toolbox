"""A game's files with the open documents' edited bytes laid over them: what a viewer reads through while a document is open.
No Qt. ``CEditedFiles(base)`` wraps any game's files (``exists``, ``read``); the object builder's ``objdoc`` and the particle
editor's effect document keep their edited bytes in it.
"""

from __future__ import annotations

from ...sources.overlay import normalize


class CEditedFiles:
    """A game's files with the open documents' edited bytes in place of their own (the viewer reads through it)."""

    def __init__(self, base) -> None:
        self.m_base = base
        self.m_edited: dict[str, bytes] = {}

    @property
    def game(self) -> str:
        return self.m_base.game

    def exists(self, path: str) -> bool:
        return normalize(path) in self.m_edited or self.m_base.exists(path)

    def read(self, path: str) -> bytes:
        found = self.m_edited.get(normalize(path))
        return found if found is not None else self.m_base.read(path)

    def __getattr__(self, name: str):  # origin, origins, paths, folder ...: the game's own
        return getattr(self.m_base, name)
