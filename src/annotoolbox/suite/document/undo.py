"""The one undo stack every document of the Toolbox uses: an island's edit session, an asset change set.

A change is a ``SCommand`` (its label and the callables that take it back and do it again); ``CUndoStack`` keeps them in
order with the saved point (``clean``), so a window can say "unsaved" and a history list can jump. Plan:
``docs/tool-suite.md`` (C2).
"""

from __future__ import annotations

from dataclasses import dataclass

LIMIT = 200  # changes kept


@dataclass
class SCommand:
    label: str
    undo: object  # callables
    redo: object
    is_neutral: bool = False  # it changes nothing the document saves (a line of another file): no "unsaved" from it


class CUndoStack:
    """Changes in order, each with how to take it back and do it again; ``clean`` is the saved point."""

    def __init__(self, limit: int = LIMIT) -> None:
        self.m_limit, self.m_commands, self.m_index, self.m_clean = limit, [], 0, 0
        self.m_listeners: list = []

    def push(self, command: SCommand) -> None:
        """A change that has been made."""
        del self.m_commands[self.m_index :]
        if self.m_clean > self.m_index:
            self.m_clean = -1  # the saved state can no longer be reached
        self.m_commands.append(command)
        self._step(len(self.m_commands), command)
        if len(self.m_commands) > self.m_limit:
            self.m_commands.pop(0)
            self.m_clean -= 1
            self.m_index -= 1
        self._changed()

    def _step(self, index: int, command: SCommand) -> None:
        """Move to ``index`` over ``command``; the saved point moves along over a neutral one it stands at."""
        if command.is_neutral and self.m_clean == self.m_index:
            self.m_clean = index
        self.m_index = index

    def undo(self) -> str | None:
        if not self.m_index:
            return None
        command = self.m_commands[self.m_index - 1]
        self._step(self.m_index - 1, command)
        command.undo()
        self._changed()
        return command.label

    def redo(self) -> str | None:
        if self.m_index >= len(self.m_commands):
            return None
        command = self.m_commands[self.m_index]
        command.redo()
        self._step(self.m_index + 1, command)
        self._changed()
        return command.label

    def top(self) -> SCommand | None:
        """The change last made and not taken back (None: none). A push gives a new one, even where the full stack
        dropped its oldest and the index did not move."""
        return self.m_commands[self.m_index - 1] if self.m_index else None

    def version(self) -> tuple[int, int]:
        """What identifies the document's history now: the top command's identity and the index."""
        return id(self.top()), self.m_index

    @property
    def dirty(self) -> bool:
        return self.m_index != self.m_clean

    def mark_clean(self) -> None:
        self.m_clean = self.m_index
        self._changed()

    def labels(self) -> list[str]:
        return [command.label for command in self.m_commands]

    def _changed(self) -> None:
        for listener in list(self.m_listeners):
            listener()
