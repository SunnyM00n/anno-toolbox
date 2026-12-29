"""Where native-archive mods (a game branch with its own archives) lie: the one rule for the branches folder.

The branches folder is ``branches`` beside the mods folder the settings name, else in the game's user folder;
whatever lists or writes branches asks ``branches_folder``. The reading of a branch's record and
mode file joins here when the Mods app lists native mods itself.
"""

from __future__ import annotations

from pathlib import Path

BRANCHES_FOLDER = "branches"  # one folder per branch under it, and the games' own folders


def branches_folder(mods_folder: str | Path, user_dir: Path) -> Path:
    """The branches folder for the mods folder of the settings (``""``: none named) and the game's user folder."""
    mods = str(mods_folder or "").strip()
    return (Path(mods).parent if mods else user_dir) / BRANCHES_FOLDER
