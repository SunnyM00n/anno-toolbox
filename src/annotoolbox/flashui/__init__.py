"""The Flash UI editor: Anno 2205's UI movies (``data/ui/*.feu``) opened, looked into, edited and built into a mod.

``uiwindow`` is the PC application (Qt, the ``desktop`` extra; ``run`` starts it), ``uicommands`` the same work on the
command line (``python -m`` on this package, or a host program's command group). ``uidoc`` is a movie open in the
editor (its element tree, properties, edits and undo), ``uiproject`` the edit file and what a build writes from it,
``uirender`` the preview of a movie's first frame; the window's menu entries others add are the Flash source's actions
(``uimodel/sources``). The movie as a UI source of the shared tools:

- ``docfacade``: the movie as an ``IUiDocument``; ``firestates``: its frame labels as states, animated depths as
  tracks, code as slots
- ``fireplace``: a frame placed into the shared draw list; ``firedraw``: its pictures, colour transforms and text
- ``firechecks``: the source's own checks of a movie; ``firesource``: the registered source
- ``firepage``: what the Flash page does through the shared core (frames, checks, comparison)
- ``flashsession``: the window's work on its documents without Qt (read an install, open a movie, check, build)
- ``gametexts``: the game's texts and data a movie names, read on demand; ``textdock``: them in the window, a text
  written as a line of the project's text edits; ``linepanel``: a text's section of the properties

The file formats are read and written in ``formats/feuread``, ``feuwrite``, ``feuedit``, ``feushape``, ``feuabc``,
``feuassets``; the install and the way a changed file reaches the game in ``othergames/ui2205``. Start at
docs/apps/flash-ui-editor.md and docs/formats/anno2205-ui-format.md.
"""
