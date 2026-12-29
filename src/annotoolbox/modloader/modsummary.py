"""The mod manager's status line, Qt-free: what a refresh says about the mods installed and on, the open profile, the
problems and the folder (``summary_line``)."""

from __future__ import annotations

from ..infra.i18n import tr
from .checks import SPlan
from .modlist import CModList


def summary_line(manager: CModList, profile: str, plan: SPlan, is_active: bool) -> str:
    """The status line of a refresh for the open ``profile`` (``""``: none open); ``is_active``: the game uses it."""
    if not profile:
        where = tr("mods.no_profile_open")
    elif is_active:
        where = tr("mods.profile_name_active", name=profile)
    else:
        where = tr("mods.profile_name", name=profile)
    return tr(
        "mods.mods_installed_problems_folder",
        mods=len(manager.m_catalog.mods),
        on=len([row for row in plan.rows if row.mod.m_parent is None]),
        where=where,
        problems=len(plan.problems),
        folder=manager.m_mods_dir,
    )
