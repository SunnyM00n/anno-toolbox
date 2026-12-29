"""The island editor (docs/apps/island-editor.md): a PC application that shows an island in 3D and edits it by hand.

``desktop/`` is the Qt application over ``editorapp`` (settings, island lists, jobs). The edit session the tools
work on (``editsession``, ``islandeditor``), the draw, each game's island formats (``formats/a7m`` for 117, 1800
and 2205, ``formats/isd`` for 2070 and 1404, ``formats/isc`` for 1701) and the other games' viewers are in
``islandkit/``. ``features`` says which optional parts this edition has.
"""
