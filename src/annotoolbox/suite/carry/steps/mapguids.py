"""The steps of the map GUID file (``map-guids.json`` of a project): the first shape was a bare table of map name to
GUID; format 1 keeps the table under ``guids`` beside the format number."""

from __future__ import annotations


def _table_under_guids(record: dict) -> None:
    """Step 0: every top-level entry (a map name and its number, or what is not one: the reader refuses that) moves
    into ``guids``."""
    moved = {key: record.pop(key) for key in list(record) if key not in ("guids", "format")}
    held = record.get("guids")
    table = record["guids"] = held if isinstance(held, dict) else {}
    for key, value in moved.items():
        table.setdefault(key, value)


STEPS = {0: _table_under_guids}
