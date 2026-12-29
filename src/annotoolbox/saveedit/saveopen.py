"""What opening a save in the Saves app does, without Qt: the save read with its summary and the values it lets the
person change, the sessions added to the summary, the mods that are missing, the form's label of a value.

``read_save(path, game, step)`` is the work the window runs off its thread. Tests: ``tests/saveedit/test_saveopen.py``;
docs/apps/save-editor.md is the user's guide.
"""

from __future__ import annotations

import struct
from collections.abc import Callable

from ..infra.i18n import N_, tr
from . import container, edits, needed, summary
from .records import CSummary, SSection


def fields_or_note(save: container.SSaveFile, found: CSummary) -> list[edits.SField]:
    """The save's editable values; a save whose values do not read is shown read only, with the reason as a note
    of its summary ``found`` (its summary and tree still open)."""
    try:
        return edits.fields(save)
    except (ValueError, struct.error) as e:
        found.note(N_("saves.values_not_read"), error=str(e))
        return []


def read_save(path, game: str, step: Callable[[], None]) -> tuple[container.SSaveFile, CSummary, list[edits.SField]]:
    """The save at ``path`` read once (the copy the app works on) with its summary and values; ``step()`` is called
    between the steps, where a stopped read ends."""
    save = container.open_file(path, game)
    step()
    found = summary.summarize(save)
    step()
    return save, found, fields_or_note(save, found)


def add_sessions(found: CSummary, section: SSection | Exception | None) -> None:
    """The sessions' section into the summary before its last one; a read that failed is a note instead."""
    if isinstance(section, Exception):
        found.note(N_("saves.sessions_islands_not_read"), error=str(section))
    elif section is not None:
        found.m_sections.insert(len(found.m_sections) - 1, section)


def missing_count(needs: list[needed.SNeed]) -> int:
    """How many of the mods a save needs are not installed in the version it was made with."""
    return sum(entry.state != needed.INSTALLED for entry in needs)


def form_label(field: edits.SField, names: object) -> str:
    """A form field's label with the name of the asset it is about, once the game's names are read."""
    name = getattr(names, "asset", None)
    who = edits.who_text(field, name, getattr(names, "ware", None))
    return tr(field.label, who=who) if who else tr(field.label)
