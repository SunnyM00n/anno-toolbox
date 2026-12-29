"""The Contract dock's rows, without Qt: what a scene's shipped original asks of it and how much of that the open scene
carries, as the sections of docs/ui-editor-rework.md section 2.

``rows_of(coverage)`` turns a coverage record (``kinds`` of ``name/total/covered``, ``missing`` and ``fatal`` lines of the
form ``write <path>``, ``list <path>``, ``item write <path>[<field>]`` ...; no import of the provider's class) into
rows: a summary per kind, then each line under its section. A missing write, list or item write is a **refusal** (the
game waits for it); a missing read is only **unused** ("available, unused", never "missing").
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..infra.i18n import N_

REFUSAL, UNUSED, HELD = "refusal", "unused", "held"
WAITS = "waits"  # the group of the writes the engine waits for
# What a state reaches beyond its data: a popup's and a drop's place come back as fields of the scene's files, so a
# replacement that leaves them out has the game wait for them (docs/ui/117/scenes.md, "Events and values come back").
WAITED_FOR = frozenset({"GlobalPosition", "GlobalPopupPosition", "DropSuccessful"})
SECTIONS = {
    WAITS: N_("ui.contract_waits"),
    "write": N_("ui.contract_writes"),
    "read": N_("ui.contract_reads"),
    "list": N_("ui.contract_lists"),
    "item write": N_("ui.contract_item_writes"),
    "item read": N_("ui.contract_item_reads"),
    "scene ends": N_("ui.contract_scene_ends"),
}
KIND_SECTIONS = {
    "writes": "write",
    "reads": "read",
    "lists": "list",
    "item reads": "item read",
    "item writes": "item write",
}
LEVELS = {
    REFUSAL: N_("ui.contract_level_refusal"),
    UNUSED: N_("ui.contract_level_unused"),
    HELD: N_("ui.contract_level_held"),
}
FATAL_SECTIONS = frozenset({"write", "list", "item write", "scene ends"})


@dataclass(frozen=True)
class SContractRow:
    """One row: its ``section`` (a key of ``SECTIONS``), its ``level`` and its ``text`` ("" for a section's summary
    whose ``count`` says it)."""

    section: str
    level: str
    text: str
    covered: int = -1
    total: int = -1

    @property
    def is_summary(self) -> bool:
        return self.total >= 0


def section_of(line: str) -> str:
    """The section a coverage line belongs to: the longest of ``SECTIONS`` its text starts with ("write" for any other)."""
    for name in sorted(SECTIONS, key=len, reverse=True):
        if line.startswith(f"{name} "):
            return name
    return "write"


def is_waited_for(line: str) -> bool:
    """Whether a missing ``write`` or ``item write`` line names a field the engine waits for (``WAITED_FOR``): the
    name is the last part of the path, the one in brackets for an item's write."""
    if section_of(line) not in ("write", "item write"):
        return False
    path = line.rsplit("[", 1)[-1].rstrip("]") if "[" in line else line.split(" ", 1)[-1]
    return path.rsplit(".", 1)[-1] in WAITED_FOR


def rows_of(coverage: Any) -> list[SContractRow]:
    """The rows of ``coverage``: one summary per kind it counts, then its lines (the refusals first); the missing
    writes of the fields the engine waits for are listed again in their own group, ``WAITS``, after the summaries."""
    rows = []
    for kind in coverage.kinds:
        section = KIND_SECTIONS.get(kind.name, kind.name)
        if section not in SECTIONS:
            continue
        held = kind.covered >= kind.total
        level = HELD if held else (REFUSAL if section in FATAL_SECTIONS else UNUSED)
        rows.append(SContractRow(section, level, "", kind.covered, kind.total))
    waited = [line for line in coverage.fatal if is_waited_for(line)]
    if waited:
        rows.append(SContractRow(WAITS, REFUSAL, "", 0, len(waited)))
    rows.extend(SContractRow(WAITS, REFUSAL, line) for line in waited)
    for line in coverage.fatal:
        rows.append(SContractRow(section_of(line), REFUSAL, line))
    for line in coverage.missing:
        rows.append(SContractRow(section_of(line), UNUSED, line))
    return rows


def is_held(rows: list[SContractRow]) -> bool:
    """Whether the scene carries the whole contract: no row is a refusal or unused."""
    return not any(row.level != HELD for row in rows)
