"""The table of the files a person has on disk (``SKind``, ``KINDS``): the format each is written in (key ``format``;
``legacy_key``: an earlier key, read as the number and dropped), ``steps`` (from a format to the next; a format without
one is only a new number) and ``list_key`` (a file that was a bare list). A change to a file is made here first: a new
format, a step appended (never inserted) and a test with a sample of the old shape (``tests/suite/carry/``). A key that
is retired (a switch whose feature is always on) is a step too: ``steps.retired.dropping(path, ...)``, appended with
the number one higher. ``current`` None:
no number (``userlang``; renamed ids are rows of ``infra/langrenames``). Not kinds: an app's window layout lives in the
settings file, and the build cache's files are made again from the game (``infra/keptstore``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from .steps import mapguids, versionkey
from .steps import toolboxsettings as settings

Step = Callable[[dict], None]


@dataclass(frozen=True)
class SKind:
    """One kind of file: its name, the format it is written in now, the key that holds it, the key it was held under
    before (empty: none) and the steps that carry an older file on."""

    name: str
    current: int | None = None
    key: str = "format"
    legacy_key: str = ""
    steps: dict[int, Step] = field(default_factory=dict)
    list_key: str = ""  # an earlier file that was a bare JSON list: read as ``{list_key: the list}`` in format 0


def _kind(
    name: str,
    current: int | None = None,
    legacy_key: str = "",
    steps: dict[int, Step] | None = None,
    list_key: str = "",
) -> SKind:
    return SKind(name, current, "format", legacy_key, steps or {}, list_key)


KINDS: dict[str, SKind] = {
    kind.name: kind
    for kind in (
        _kind("settings", settings.CURRENT, "settings_version", settings.STEPS),
        _kind("project", 1),  # project.json
        _kind("changeset", 2),  # the asset editor's edits per game; a format 1 file only gains the number
        _kind("textedits", 1),
        _kind("slotlinks", 1),
        _kind("islandedits", 2, "version", versionkey.STEPS),
        _kind("liverecord", 1),
        _kind("provenance", 2, "version", versionkey.STEPS),
        _kind("guiedits2070", 2, "version", versionkey.STEPS),  # gui-edits/anno2070.json of the old interface
        _kind("flashedits", 1),  # the Flash UI editor's edit file
        _kind("handover", 1),  # handover.json of an imported project
        _kind("layered", 1),  # layered.json of an imported project
        _kind("importjournal", 1),  # import-state.json of an import under way
        _kind("importpending", 1, list_key="folders"),  # the registry of imports to resume: it was a bare list
        _kind("appsdisabled", 1, list_key="ids"),  # disabled.json: it was a bare list of app ids
        _kind("appsenabled", 1, list_key="ids"),
        _kind("addonparts", 1, list_key="ids"),  # addon-parts.json of a project
        _kind("fieldnames", 1),  # the UI editor's names for field ids
        _kind("samples", 1),  # the UI editor's sample values
        _kind("userlang"),  # the user's own language files: no number, a renamed id is a row of ``infra/langrenames``
        _kind("keptmoved", 1),  # migrated.json of a game's cache folder: the move out of the workspace is done
        _kind("roadpieces", 1),  # the road piece editor's hand-laid layout
        _kind("archiverecord", 1),
        _kind("importmeta", 1),
        _kind("assetviews", 1),
        _kind("previewdefaults", 1),
        _kind("mapguids", 1, steps=mapguids.STEPS),  # map-guids.json: it was a bare table of map name to GUID
        _kind("islandguids", 1),  # a project's file of the numbers its islands took
        _kind("converterguids", 1),  # a registry of GUIDs: a key to the number it took
        _kind("quirks", 1),
        _kind("samplesets", 1),
        _kind("builds", 1),
        _kind("items", 1),
        _kind("wiring", 1),
    )
}


def current_of(name: str) -> int:
    """The format a kind is written in now (a kind with a number)."""
    current = KINDS[name].current
    if current is None:
        raise KeyError(f"{name} has no format number")
    return current
