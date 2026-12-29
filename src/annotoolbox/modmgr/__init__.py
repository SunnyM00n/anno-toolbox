"""The mod manager: the installed mods of Anno 117 and 1800, their profiles, the order the mod loader gives them, what
is wrong before the game starts and what the last start said. Start at ``manager.CModManager``; the window is
``window.CModManagerWindow`` (the Toolbox's Mods app). The user's guide is docs/apps/mod-manager.md.

The Qt-free parts the Mod diff shares live in ``modloader/`` (``modlist.CModList``, profiles, catalog, checks, install,
details, modsummary, profileguard); ``manager``, ``gameguard``, ``archivegames`` and ``projectinstall`` are here beside
the window.

Qt parts: ``window``, ``installspage`` (the Installs tab), ``modtree``, ``orderview``.
"""
