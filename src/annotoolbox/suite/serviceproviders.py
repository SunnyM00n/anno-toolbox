"""The built-in providers of the bus (``suite.appbus``): the services an app answers for the others, registered without
the app's page being made.

``register()`` is what the bus calls on first use; each provider loads its app's modules when it is asked, as
``suite.apps`` loads a page's. Like ``apps`` it is where the apps are put together, so it may import them.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from . import appbus


def _island_check_files(payload: dict) -> dict:
    """The island editor's look-up of the model files a game's islands place (``island.check_files``)."""
    from ..editor.islandfiles import check_islands

    with tempfile.TemporaryDirectory(
        ignore_cleanup_errors=True, prefix="anno-island-files check-"
    ) as scratch:  # the editor's PNGs: gone after
        report = check_islands(
            payload["game"],
            Path(payload["folder"]),
            Path(scratch),
            payload["count"],
            lambda path: print(f"  island {path}", file=sys.stderr),
        )
    return {"configs": sorted(report.configs), "lines": report.lines()}


def register() -> None:
    """Register every built-in provider with the bus."""
    appbus.provide("island.check_files", _island_check_files, "islands")
