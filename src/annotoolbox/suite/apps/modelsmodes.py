"""The Models app's modes (no Qt): View, Objects and Particles, the three apps it holds, and what each starts on.

``MODES`` lists them; a mode's ``state`` is the key its page keeps its own settings under (the key of the app it was before
the merge, so a saved settings file is read as it is). ``ALIASES`` are the older app keys (``viewer``, ``objects``,
``particles``) with the mode each one now means. ``start_of`` says which game and file a page opens when it is made.
The window is ``modelshost``; docs/apps/models.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...infra.i18n import N_

APP = "models"  # the key of the app, and of its own remembered state (``mode``)
MODE = "mode"  # the state's entry: the mode the page was left on


@dataclass(frozen=True)
class SMode:
    """One mode: its key, string ids of its tab's text and tool tip, the icon of its tab and the settings key of its page."""

    key: str
    label: str
    tip: str
    icon: str
    state: str


MODES = (
    SMode("view", N_("models.mode_view"), N_("models.mode_view_tip"), "app_viewer", "viewer"),
    SMode("objects", N_("models.mode_objects"), N_("models.mode_objects_tip"), "app_objects", "objects"),
    SMode("particles", N_("models.mode_particles"), N_("models.mode_particles_tip"), "app_particles", "particles"),
)
DEFAULT = MODES[0].key
ALIASES = tuple((mode.state, mode.key) for mode in MODES)


def mode_by_key(key: str) -> SMode:
    """The mode ``key`` names, the default one for a key that is none."""
    return next((mode for mode in MODES if mode.key == key), MODES[0])


def mode_of(apps: dict) -> str:
    """The mode the page was left on (``apps``: ``Settings.apps``); the default for none or an unknown one."""
    state = apps.get(APP)
    kept = state.get(MODE) if isinstance(state, dict) else None
    return next((mode.key for mode in MODES if mode.key == kept), DEFAULT)


def start_of(last: dict, selected: str, can_show: bool) -> tuple[str, str]:
    """The game and the file a page opens when it is made: the Toolbox's selected game when the page can show it
    (the file only when it was kept for that game), else the game and file it had open last. ``last`` is the page's
    own state."""
    if selected and can_show:
        file = last.get("file") if last.get("game") == selected else ""
        return selected, str(file or "")
    return str(last.get("game") or ""), str(last.get("file") or "")
