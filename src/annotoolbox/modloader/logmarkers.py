"""What the mod loader's log says when a patch or a mod is lost: one list of the phrases, each with a severity.

The loader prints these phrases for a patch it did not apply or a mod it left out (docs/engine-modloader.md,
"Everything that fails without a word"). ``LOST`` marks the phrases that mean a ModOp found nothing to patch, which a
test round counts as its problems; ``SUSPECT`` the others, which the load log reader (``loadlog``) and the loader check
(``scripts/loader_log.py``) also report. ``texts(severity)`` is a view for a caller that matches by substring and
``pattern(severities)`` one for a caller that matches by regular expression; both start from ``MARKERS``. Stdlib only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

LOST = "lost"  # a patch found nothing to patch
SUSPECT = "suspect"  # a loss or a refusal of another kind: a skipped include, a disabled mod, a bad attribute


@dataclass(frozen=True)
class SMarker:
    text: str  # as the loader prints it; matched without regard to case where a regular expression is used
    severity: str


MARKERS = (
    SMarker("No matching node", LOST),
    SMarker("Can't find file to patch", LOST),
    SMarker("Can't find file", SUSPECT),
    SMarker("doesn't match", SUSPECT),
    SMarker("Failed to parse", SUSPECT),
    SMarker("Unknown ModOp", SUSPECT),
    SMarker("Include file", SUSPECT),
    SMarker("is disabled", SUSPECT),
    SMarker("not the correct game version", SUSPECT),
    SMarker("Doesn't contain", SUSPECT),
    SMarker("Failed to get root", SUSPECT),
    SMarker("is missing", SUSPECT),
    SMarker("is incompatible", SUSPECT),
    SMarker("not found", SUSPECT),
    SMarker("Cannot specify", SUSPECT),
    SMarker("Invalid ModID", SUSPECT),
    SMarker("Nothing matches", SUSPECT),
    SMarker("needs attribute", SUSPECT),
)


def texts(*severities: str) -> tuple[str, ...]:
    """The phrases of the given severities (all of them when none is named), in the list's order."""
    return tuple(marker.text for marker in MARKERS if not severities or marker.severity in severities)


def pattern(*severities: str) -> re.Pattern[str]:
    """One case-blind expression that matches any phrase of the given severities (all when none is named)."""
    return re.compile("|".join(re.escape(text) for text in texts(*severities)), re.IGNORECASE)
