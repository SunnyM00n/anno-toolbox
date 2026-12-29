"""The step of the files that held their format number under ``version`` (island edits, the provenance sidecar, the old
interface's dialog edit): format 1 was that key, format 2 holds it under ``format`` like every other file."""

from __future__ import annotations


def _number_under_format(record: dict) -> None:
    """Step 1: ``version`` goes (the flow sets ``format``); nothing else of the file changes."""
    record.pop("version", None)


STEPS = {1: _number_under_format}
