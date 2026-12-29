"""The settings file's steps: a file saved by an earlier version is brought to the shape this one reads, once, before
``CSettings`` takes its values.

A step changes a name or moves a value and never drops what the person chose; the one exception is a retired key
(a switch whose feature is proven and always on): ``retired.dropping`` makes that step. Step 2 (``flashini``) takes the Flash ini in.
Step 3 (``modelsapp``) names the Models app. ``STEPS`` maps the format a step starts from (the number of steps the file has been through; ``settings_version``
before ``format``) to the step; a new one is appended, with a test in ``tests/suite/carry/test_carry_steps.py``.
Where it is run: ``carry.open("settings", path)``.
"""

from __future__ import annotations

from . import flashini, modelsapp

ISLANDS = "islands"  # the island editor's entry in ``apps``
# the island editor's values that lay among the Toolbox's own until step 1, with the value each starts as
ISLAND_DEFAULTS: dict[str, object] = {
    "brush_falloff": "smooth",  # the start values of a new island
    "snap_places": "off",
    "snap_turns": "off",
    "snap_onto_ground": False,
    "layout": {},  # the window's geometry and dock state, base64
}
LOOK_ALIASES = {"windows11": "winui3"}  # an earlier name of the look, as a settings file may still hold it


def _own_window_on(record: dict) -> None:
    """Step 0: "View in its own window" is on by default, but the Settings window stored every switch, so an
    earlier file holds the old default as a choice; it is turned on once. The file's own number replaces the version
    of the switches' defaults (``view_switches_version``); the look's earlier name is renamed."""
    seen = record.pop("view_switches_version", 0)
    switches = record.get("view_switches")
    if (not isinstance(seen, int) or seen < 1) and isinstance(switches, dict) and switches.get("own_window") is False:
        record["view_switches"] = {**switches, "own_window": True}
    if isinstance(record.get("look"), str):
        record["look"] = LOOK_ALIASES.get(record["look"], record["look"])


def _islands_apart(record: dict) -> None:
    """Step 1: the island editor's values move into ``apps["islands"]`` (a value already there wins; one of another
    kind than its default is dropped, as ``CSettings.load`` drops it elsewhere)."""
    moved = {key: record.pop(key) for key in ISLAND_DEFAULTS if key in record}
    moved = {key: value for key, value in moved.items() if type(value) is type(ISLAND_DEFAULTS[key])}
    if not moved:
        return
    apps = record.get("apps")
    if not isinstance(apps, dict):
        apps = record["apps"] = {}
    held = apps.get(ISLANDS)
    island = apps[ISLANDS] = held if isinstance(held, dict) else {}
    for key, value in moved.items():
        island.setdefault(key, value)


STEPS = {0: _own_window_on, 1: _islands_apart, 2: flashini.importing, 3: modelsapp.carrying}
CURRENT = len(STEPS)  # the format of a file this version has written
