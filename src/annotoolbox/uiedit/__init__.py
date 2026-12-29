"""The UI editor: the Phoenix UI files of 117, 1800 and the History Editions browsed, previewed, edited and built into a mod.

Start at ``uiwindow.CUiWindow`` (the Toolbox's UI app, alone with ``anno-toolbox uiedit``); docs/tool-suite.md section 20 is the
design, docs/apps/ui-editor.md the user's guide. The engine behind it (files, elements, bindings, animations, placing,
effects, play state) is ``uiengine``, the drawing's shared parts are ``uicore``'s. The parts, each one job:

- ``canvas`` / ``linearcanvas`` / ``gpucanvas``: the drawing of a ``uicore`` frame; ``phoenixdraw``: what its backends
  ask of the Phoenix engine (and the registered source it draws, over ``uiengine/phoenixsource``); ``fonts``: the game's fonts for the Qt text drawing
- ``worldimage``: the 3D scene behind the preview (``uicore.worldscene``) as pictures, ``worldrender`` a model or an
  island drawn as it (the effects that read it are ``uiengine/world``), ``worldmenu`` its View menu
- ``preview``, ``previewpick`` (its pointer), ``designselect`` (the selection across files), ``graphview``, ``panels``,
  ``inspector``, ``timeline``, ``pickers``, ``uidocks``, ``doctabs``, ``uiwindow``: the window (Qt)
- ``playmode`` / ``playswitch``: Play mode and the switch between its engines; ``checkdock``: the checks dock, ``buildcheck``: its Build tab
- ``oldpage`` / ``uihost``: the old interface and the other pages the host shows
"""
