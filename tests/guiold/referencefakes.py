"""A synthetic reference sheet and the dialog it describes: what the reference tests read."""

from __future__ import annotations

import json
from pathlib import Path

from tests.guiold.guioldfakes import window

from annotoolbox.guiold import files, gui2070
from annotoolbox.guiold.reference2070 import CReference, parse
from annotoolbox.sources import gametree

SCALE_DOWN = "MainMenuUtils.ButtonScaleDown(arg.Sender)"


def sheet(root: dict, readings: int = 3, dialog: str = "MENU", extra: dict | None = None) -> CReference:
    """A sheet of one dialog whose root record is ``root`` (``k`` holds the children by name path part)."""
    data = {
        "format": 1,
        "game": "anno2070",
        "build": "3.0.8051.0",
        "dates": ["2026-12-21"],
        "readings": readings,
        "counts": {},
        "dialogs": {dialog: {"readings": {"1920x1080": readings}, "sizes": {"1920x1080": {f"{dialog}#1": root}}}},
    }
    data["dialogs"].update(extra or {})
    return parse(json.dumps(data))


def shown(**kids: dict) -> dict:
    """A shown root record with children (name path part -> record, ``#1`` added)."""
    return {"s": 1, "k": {f"{name}#1" if "#" not in name else name: record for name, record in kids.items()}}


def menu(tmp_path: Path, *children: str) -> tuple[files.COldGui, gui2070.SWidget]:
    """The dialog ``MENU`` of ``children`` (window texts) over an empty install."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    old = files.COldGui(gametree.loose_tree(tmp_path))
    text = window("FRAME", "MENU", 0, 0, 400, 300, "".join(children))
    return old, gui2070.parse_widget_file(text.encode("utf-8"))
