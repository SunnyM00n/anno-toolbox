"""The step of the Models app: the Viewer, the object builder and the particle editor became the modes of one app.

What the three kept under their own keys of ``apps`` (their game, file, layout, export folder) stays where it is: each mode's
window reads it there. The step moves what named an app: the app the Toolbox was left on (``apps["shell"]["app"]`` and
the one of an app run alone) becomes ``models``, with the mode that app stands for in ``apps["models"]["mode"]``; the ids
of the commands the person used last (``apps["commandpalette"]["recent"]``) and the keys the person gave (``apps["keys"]``)
change their app prefix. A value already there wins.
"""

from __future__ import annotations

MODES = {"viewer": "view", "objects": "objects", "particles": "particles"}  # an app key before: the mode it is now
APP = "models"
LAST_APP_ENTRIES = ("shell", "shell_single")  # the entries of ``apps`` that keep the app the window was left on


def _entry(apps: dict, key: str) -> dict:
    found = apps.get(key)
    if not isinstance(found, dict):
        found = apps[key] = {}
    return found


def _renamed(command_id: str) -> str:
    app, dot, rest = command_id.partition(".")
    return f"{APP}.{rest}" if dot and app in MODES else command_id


def carrying(record: dict) -> None:
    """Step 3: the saved front app and the ids of the commands used before name the Models app."""
    apps = record.get("apps")
    if not isinstance(apps, dict):
        return
    for name in LAST_APP_ENTRIES:
        last = apps.get(name)
        if isinstance(last, dict) and last.get("app") in MODES:
            _entry(apps, APP).setdefault("mode", MODES[last["app"]])
            last["app"] = APP
    palette = apps.get("commandpalette")
    if isinstance(palette, dict) and isinstance(palette.get("recent"), list):
        palette["recent"] = [_renamed(found) if isinstance(found, str) else found for found in palette["recent"]]
    keys = apps.get("keys")
    if isinstance(keys, dict):
        apps["keys"] = {_renamed(found): value for found, value in keys.items()}
