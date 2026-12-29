"""The mod manager window's menu bar (Qt): Profile, Mods, Check and Game, each entry bound to a method of the window.

``build(window)`` adds the menus and sets the actions the window enables and disables later (``m_install_actions``,
``m_remove_action``, ``m_import_action``, ``m_rescan_action``, ``m_check_action``, the compare actions,
``m_activate_action``, ``m_check_menu``) and ``m_menu_tips`` (an entry's own tip, back when a job ends). Split from ``window`` so the
window keeps room for the pages a mod kind adds.
"""

from __future__ import annotations

from PySide6.QtGui import QAction, QKeySequence

from ..infra.i18n import tr


def _add(menu, text: str, slot, keys: str = "", tip: str = "") -> QAction:
    action = menu.addAction(text)
    action.triggered.connect(lambda _c=False: slot())
    if keys:
        action.setShortcut(QKeySequence(keys))
    if tip:
        action.setStatusTip(tip)
    return action


def build(window) -> None:
    """The window's menu bar. ``window``: the ``CModManagerWindow``."""
    _profile_menu(window)
    _mods_menu(window)
    _check_menu(window)
    _game_menu(window)


def _profile_menu(window) -> None:
    profile = window.menuBar().addMenu(tr("mods.menu.profile"))
    actions = window.m_profiles
    _add(profile, tr("mods.new"), actions.new_profile)
    _add(profile, tr("mods.copy"), actions.copy_profile)
    _add(profile, tr("mods.rename"), actions.rename_profile)
    _add(profile, tr("mods.delete"), actions.delete_profile)
    profile.addSeparator()
    window.m_activate_action = _add(
        profile, tr("mods.make_active"), actions.make_active, tip=tr("mods.tip.profile_game_starts")
    )
    _add(
        profile,
        tr("mods.no_mods_next_start"),
        actions.deactivate,
        tip=tr("mods.tip.empty_activeprofile_game_starts_clean"),
    )


def _mods_menu(window) -> None:
    mods = window.menuBar().addMenu(tr("mods.menu.mods"))
    window.m_install_actions = [
        _add(mods, tr("mods.install_mod_folder"), window.install_folder),
        _add(mods, tr("mods.install_zip"), window.install_zip),
        _add(
            mods,
            tr("mods.install_built_project"),
            window.install_project,
            tip=tr("mods.tip.open_projects_build_project_window"),
        ),
    ]
    window.m_remove_action = _add(
        mods, tr("mods.remove_selected_mod"), window.remove_selected, "Del", tip=tr("mods.tip.to_recycle_bin")
    )
    window.m_import_action = _add(
        mods,
        tr("common.import_selected_mod"),
        window.import_selected,
        tip=tr("common.import_selected_mod_tip"),
    )
    window.m_menu_tips = {
        action: action.statusTip()
        for action in (*window.m_install_actions, window.m_remove_action, window.m_import_action)
    }
    mods.addSeparator()
    window.m_rescan_action = _add(mods, tr("mods.rescan"), window.rescan, "F5")
    _add(mods, tr("mods.open_mods_folder"), window.open_folder)


def _check_menu(window) -> None:
    check = window.menuBar().addMenu(tr("common.menu.check"))
    window.m_check_action = _add(
        check,
        tr("mods.check_mods"),
        window.deep_check,
        "F7",
        tr("mods.mod_lint_every_operation_games"),
    )
    check.addSeparator()
    window.m_diff_mod_action = _add(
        check, tr("mods.compare_mod_page"), window.diff_mod, tip=tr("mods.tip.what_changes_game")
    )
    window.m_diff_profile_action = _add(
        check, tr("mods.compare_mods_page"), window.diff_profile, tip=tr("mods.tip.where_they_collide")
    )
    window.m_report_action = _add(
        check, tr("moddiff.export_report"), window.export_comparison, tip=tr("moddiff.tip.comparison_markdown_csv")
    )
    _add(check, tr("moddiff.choose_folder_loose_files"), window.compare_loose_files)
    window.m_check_menu = check  # the window connects its ``_diff_actions`` to ``aboutToShow``


def _game_menu(window) -> None:
    game = window.menuBar().addMenu(tr("mods.menu.game"))
    _add(
        game,
        tr("mods.reload_running_game"),
        window.reload_game,
        "Ctrl+R",  # Shift+F3 is Find previous; the game's own reload key stays Shift+F3 in the game
        tr("mods.asks_running_game_hot_reload"),
    )
