"""The record every registry of measured values holds, and the switch of an ablation run (a run without them).

Start at ``SMeasuredRecord`` and ``CRegistry``: a registry module lists its records, may give ``build`` a default by
subclassing, and hands its readers the methods of one ``CRegistry``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

NO_SWITCH = object()  # a neutral for a rule the code has no other way for: an ablation run keeps the value


@dataclass(frozen=True)
class SMeasuredRecord:
    ident: str
    value: object  # what the code uses
    neutral: object  # what an ablation run uses instead: a plain reading of our own, no claim about the game
    source: str  # the values the running game showed, captures or look it was read from or set against
    date: str
    question: str  # what a file or the program has to say
    build: str  # the game build it was read from

    @property
    def area(self) -> str:
        return self.ident.split(".", 1)[0]  # an ident without a dot is an area of its own


class CRegistry:
    """The records of one registry and what is switched off in them, by ident or by area."""

    def __init__(self, entries: Iterable[SMeasuredRecord]) -> None:
        self.m_records = {record.ident: record for record in entries}
        self._m_off: set[str] = set()  # the idents and areas switched off for the run in progress
        self._m_forget: list[Callable[[], None]] = []

    def value(self, ident: str) -> Any:
        """The value the code uses: the measured one, or the neutral while it is switched off (``KeyError``: no
        record)."""
        record = self.m_records[ident]
        is_off = ident in self._m_off or record.area in self._m_off
        return record.neutral if is_off and record.neutral is not NO_SWITCH else record.value

    def known(self, ident: str) -> bool:
        """Whether ``ident`` names a record, switched off or not."""
        return ident in self.m_records

    def off(self) -> tuple[str, ...]:
        """The names switched off, sorted: a part of what a result that rests on them is kept by."""
        return tuple(sorted(self._m_off))

    def on_switch(self, forget: Callable[[], None]) -> None:
        """``forget`` runs whenever something is switched: for a keep that holds results of a measured rule."""
        self._m_forget.append(forget)

    def switch_off(self, *names: str) -> None:
        """The named records or areas (every area without a name) give their neutral until ``reset``."""
        areas = {record.area for record in self.m_records.values()}
        unknown = set(names) - areas - set(self.m_records)
        if unknown:
            raise KeyError(", ".join(sorted(unknown)))  # an unknown name must not pass as switched off
        self._m_off.update(names or areas)
        self._tell()

    def reset(self) -> None:
        """Every record on again."""
        self._m_off.clear()
        self._tell()

    @contextmanager
    def without(self, *names: str) -> Iterator[None]:
        """``switch_off`` inside the block, then what was off before it."""
        before = set(self._m_off)
        self.switch_off(*names)
        try:
            yield
        finally:
            self._m_off = before
            self._tell()

    def _tell(self) -> None:
        for forget in self._m_forget:
            forget()
