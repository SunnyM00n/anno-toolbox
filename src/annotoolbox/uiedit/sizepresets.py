"""The preview's interface sizes in the UI editor's window (Qt): the presets the open game's asset holds, as View > Window
shape > Interface size entries, with the factors a chosen mod's ModOps change marked.

The presets are read through what the engine hands in (``window.m_scaling``, ``uicore.interfaces.IScalingPresets``),
never typed in; the menu is filled again when the game's data is there (``refill``) or the mods change.
A size cannot be added: the game has six, and says so in the menu.
docs/apps/ui-editor.md, "The interface size".
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QFileDialog

from ..infra.i18n import tr
from ..uicore.interfaces import IScalingPreset

MODS = "size_mods"  # the mod folders whose ModOps change the sizes, kept in the app's settings
LAST_IN_MENU = 4  # the game's options menu has entries for the presets 0 to 4 [I]


def folders(window) -> list[str]:
    from .previewmenus import kept

    return [path for path in kept(window).get(MODS, []) if isinstance(path, str)]


def presets(window) -> list[IScalingPreset]:
    """The presets of the open game with the chosen mods' changes; none while the game's data is not there."""
    data, source = getattr(window, "game_data", None), getattr(window, "m_scaling", None)
    if data is None or source is None:
        return []
    asset = data.m_assets.element(source.ASSET)
    if asset is None:
        return []
    chosen = tuple(folders(window))
    kept_for = getattr(window, "m_size_presets", None)
    if kept_for is not None and kept_for[0] == (id(data), chosen):
        return kept_for[1]
    found = source.with_mods(asset, [Path(path) for path in chosen])[0] if chosen else source.read(asset)
    window.m_size_presets = ((id(data), chosen), found)
    return found


def factors(window) -> list[float]:
    return [each.factor for each in presets(window)]


def label(preset: IScalingPreset) -> str:
    text = f"{preset.name}  " + tr("ui.interface_size_option", percent=f"{preset.factor * 100:g}")
    if preset.is_changed:
        text += tr("ui.size_changed", base=f"{preset.base * 100:g}", mods=", ".join(preset.mods))
    return text


def refill(window) -> None:
    """The Interface size submenu from the presets now known."""
    from .previewmenus import kept_interface_size, set_interface_size

    menu = getattr(window, "size_menu", None)
    if menu is None:
        return
    menu.clear()
    found = presets(window)
    if not found:
        menu.addAction(tr("ui.size_no_game")).setEnabled(False)
    group = QActionGroup(menu)
    current = kept_interface_size(window)
    for preset in found:
        action = menu.addAction(
            f"&{preset.index + 1} {label(preset)}", lambda f=preset.factor: set_interface_size(window, f)
        )
        action.setCheckable(True)
        action.setChecked(preset.factor == current)
        if preset.index > LAST_IN_MENU:
            action.setToolTip(tr("ui.size_not_in_menu"))
        group.addAction(action)
    menu.addSeparator()
    menu.addAction(tr("ui.size_cannot_add")).setEnabled(False)
    menu.addAction(tr("ui.size_mods_take"), lambda: take_mod(window))
    menu.addAction(tr("ui.size_mods_forget"), lambda: forget_mods(window)).setEnabled(bool(folders(window)))


def take_mod(window) -> None:
    """Ask for a mod folder whose ModOps may change the sizes, and show its factors."""
    from .previewmenus import kept

    path = QFileDialog.getExistingDirectory(window, tr("ui.size_mod_folder"))
    if path and path not in folders(window):
        kept(window)[MODS] = [*folders(window), path]
        _changed(window)


def forget_mods(window) -> None:
    from .previewmenus import kept

    kept(window)[MODS] = []
    _changed(window)


def _changed(window) -> None:
    """The mods changed: the factors are read again, and the preview follows when the kept size's factor moved."""
    window.m_size_presets = None
    game_data_arrived(window)


def game_data_arrived(window) -> None:
    """The game's data (or the mods' changes) is there: the menu is filled and a kept preset takes its factor."""
    from .previewmenus import kept_interface_size

    refill(window)
    size = kept_interface_size(window)
    if window.m_ctx is not None and size != window.m_ctx.m_ui_scaling:
        window._set_view(ui_scaling=size)
