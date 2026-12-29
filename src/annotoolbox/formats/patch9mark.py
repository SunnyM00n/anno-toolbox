"""2070's ``maindata/patch9.rda`` and the mark that says it is the island editor's archive, not the game's own.

The editor writes the archive with the edited islands and a marker file in it; ``is_ours`` tells the two apart. Both the
editor's delivery and a conversion's reading of the install ask it, so it stands here, below both.
"""

from __future__ import annotations

from pathlib import Path

from .rda import CRdaArchive
from .toolid import EARLIER_ID, TOOL_ID

PATCH = "maindata/patch9.rda"
MARKER = f"data/{TOOL_ID}/islands.txt"  # in our archive: which islands it carries
EARLIER_MARKER = (
    f"data/{EARLIER_ID}/islands.txt"  # an archive written before the rename is still ours; the next build replaces it
)


def is_ours(path: Path) -> bool:
    """Whether the archive at ``path`` is the editor's: it holds the marker file. False for the game's own, a missing or
    a broken file."""
    try:
        entries = CRdaArchive(path).entries
        return MARKER in entries or EARLIER_MARKER in entries
    except (OSError, ValueError):
        return False
