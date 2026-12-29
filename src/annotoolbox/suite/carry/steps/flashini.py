"""The step that takes the Flash UI editor's own ini into the Toolbox's settings: its game folder, build folder, export
folder and text language become ``apps["ui"]["flash"]``. The step works in memory and leaves the ini where it is (the
flow touches no file before ``save``); once the settings are saved at the next format, the step does not run again.

The ini is the one Qt's ``QSettings`` wrote for the organisation and application ``flashui`` (Windows:
``%APPDATA%/flashui/flashui.ini``, elsewhere ``$XDG_CONFIG_HOME`` or ``~/.config``); ``ANNO_FLASHUI_INI`` names another
file (the tests'). A value already in the settings wins; an ini of a later Toolbox (its ``[carry] format`` is newer) is
not read. What an earlier settings file kept under ``apps["flashui"]`` (the language) moves to the same place.
"""

from __future__ import annotations

import os
from pathlib import Path

INI_FORMAT = 1  # the number the editor's ini carried (``[carry] format``); a later one is not ours to read
ENVIRONMENT = "ANNO_FLASHUI_INI"
KEYS = ("game", "out", "export", "text_language")
EARLIER_APP = "flashui"  # the entry of ``apps`` before the Flash page's values lay under the UI app


def ini_path() -> Path:
    named = os.environ.get(ENVIRONMENT)
    if named:
        return Path(named)
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "flashui" / "flashui.ini"


def read_ini(path: Path) -> dict[str, str]:
    """The ini's keys (``group/key``; the General group's own are bare) with the text ``QSettings`` wrote them as."""
    values: dict[str, str] = {}
    group = ""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return values
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            group = "" if line[1:-1] == "General" else line[1:-1]
        elif "=" in line and not line.startswith((";", "#")):
            key, _, value = line.partition("=")
            if len(value) > 1 and value[0] == value[-1] == '"':
                value = value[1:-1]
            if not value.startswith("@"):  # a Qt type this editor never wrote
                values[f"{group}/{key}" if group else key] = value.replace("\\\\", "\\")
    return values


def _flash_record(record: dict) -> dict:
    apps = record.get("apps")
    if not isinstance(apps, dict):
        apps = record["apps"] = {}
    ui = apps.get("ui")
    if not isinstance(ui, dict):
        ui = apps["ui"] = {}
    flash = ui.get("flash")
    if not isinstance(flash, dict):
        flash = ui["flash"] = {}
    return flash


def _is_newer(values: dict[str, str]) -> bool:
    try:
        return int(values.get("carry/format", 0) or 0) > INI_FORMAT
    except ValueError:
        return False


def importing(record: dict) -> None:
    """Step 2 of the settings: the ini's values and the earlier ``apps["flashui"]`` into ``apps["ui"]["flash"]``."""
    apps = record.get("apps")
    earlier = apps.pop(EARLIER_APP, None) if isinstance(apps, dict) else None
    path = ini_path()
    values = read_ini(path) if path.is_file() else {}
    is_taken = bool(values) and not _is_newer(values)
    moved = {key: values[key] for key in KEYS if values.get(key)} if is_taken else {}
    if isinstance(earlier, dict):  # the Toolbox's own record is the later one
        moved |= {key: str(value) for key, value in earlier.items() if value}
    if moved:
        flash = _flash_record(record)
        for key, value in moved.items():
            flash.setdefault(key, value)
