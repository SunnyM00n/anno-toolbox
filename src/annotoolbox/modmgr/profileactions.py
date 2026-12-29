"""The Profile menu of the Mods window (Qt): new, copy, rename and delete a profile, make one active, and start with no
mods. ``CProfileActions(window)`` is made by ``window.CModManagerWindow``, whose state they work on (``m_manager``,
``m_profile``, ``refresh``, ``_fill_profiles``, ``_allowed``, ``_failed``). docs/apps/mod-manager.md "Profiles".
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtWidgets import QInputDialog, QMessageBox

from ..infra.i18n import N_, tr
from ..modloader.profiles import CProfileError
from ..suite.widgets import dialogs

TITLE = N_("mods.mod_manager")


class CProfileActions:
    def __init__(self, window: Any) -> None:
        self.m_window = window

    def _ask_name(self, title: str, label: str, start: str = "") -> str:
        name, is_accepted = QInputDialog.getText(self.m_window, title, label, text=start)
        return name.strip() if is_accepted else ""

    def _profile_job(self, job: Callable[[], object], then: str = "") -> bool:
        """Run a change of the profiles folder, then show the profile ``then`` (default: the open one). False when
        it failed (said in a box and the status line)."""
        window = self.m_window
        try:
            job()
        except (CProfileError, OSError) as error:
            window._failed(error)
            return False
        window._fill_profiles(then or window.m_profile)
        window.refresh()
        return True

    def new_profile(self) -> None:
        name = self._ask_name(tr("mods.new_profile"), tr("mods.name_new_empty_profile"))
        if name:
            self._profile_job(lambda: self.m_window.m_manager.create_profile(name), name)

    def copy_profile(self) -> None:
        window = self.m_window
        if not window.m_profile:
            return
        name = self._ask_name(
            tr("mods.copy_profile"),
            tr("mods.name_copy_colon", name=window.m_profile),
            tr("mods.name_copy", name=window.m_profile),
        )
        if name:
            self._profile_job(lambda: window.m_manager.create_profile(name, window.m_profile), name)

    def rename_profile(self) -> None:
        window = self.m_window
        if not window.m_profile or not window._allowed():
            return
        name = self._ask_name(tr("mods.rename_profile"), tr("mods.new_name", name=window.m_profile), window.m_profile)
        if name and name != window.m_profile:
            self._profile_job(lambda: window.m_manager.m_store.rename(window.m_profile, name), name)

    def delete_profile(self) -> None:
        window = self.m_window
        if not window.m_profile:
            return
        text, verb = tr("mods.delete_profile_cannot_undone", name=window.m_profile), tr("mods.delete_profile_verb")
        if dialogs.confirm(window, tr(TITLE), text, verb, is_destructive=True):  # it cannot be taken back
            self._profile_job(lambda: window.m_manager.m_store.delete(window.m_profile), "")

    def make_active(self) -> None:
        window = self.m_window
        if window.m_profile and window._allowed():
            if self._profile_job(lambda: window.m_manager.m_store.set_active(window.m_profile)):
                window.statusBar().showMessage(tr("mods.active_profile_game_uses_next", name=window.m_profile))

    def deactivate(self) -> None:
        window = self.m_window
        if not window._allowed():
            return
        ask = QMessageBox.question(window, tr(TITLE), tr("mods.leave_activeprofile_empty_game_starts"))
        if ask == QMessageBox.StandardButton.Yes:
            self._profile_job(lambda: window.m_manager.m_store.set_active(""))
