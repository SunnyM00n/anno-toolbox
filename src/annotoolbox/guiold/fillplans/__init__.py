"""Fill plans of 2070's dialogs: which windows the game's code shows, hides or fills, with what and from where.

Start at ``registry.fill``. A plan is one module per dialog, written from the dialog's Lua and the rules of
docs/ui/old-gui-engine.md; the placing knows none of them (the values are written into a copy of the dialog).

- ``registry``: which plan fills which dialog; ``fill`` runs it and writes the values
- ``planinput``: what a plan reads (data, state) and the helpers the plans share
- ``homeplan2070``: the main menu's home page and its overlay
- ``buildmenuplan2070``: the build menu's faction row, tabs, group boxes and buttons
- ``infobarplan2070``: the info bar
- ``productionplan2070``: the production object menu
- ``houseplan2070``: the residence menu, its need circle and its card of the info strip
- ``objectbuttonsplan2070``: the object menus' info strip (maintenance, energy, ecology, hit points)
- ``panelplan2070``: the end screen, mission timer, trade popups, code window and platform notice
- ``preliminary2070``: the dialogs no screenshot shows, how far each is drawn and in which states
"""
