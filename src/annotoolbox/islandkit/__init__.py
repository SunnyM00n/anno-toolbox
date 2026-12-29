"""The island core: what an island is to a program that opens, shows or edits one, without a window or a tool.

``editsession`` is the edit document (the island's maps, objects and water, with undo) and ``sessionopen`` opens one;
``islandeditor`` reads what the view draws, the edit file and the asset library (``islandassets``, ``modelparts``);
``sessionterrain`` and ``sessionpath`` hold the ground and the path maps of a session. The brushes (``brushes``,
``cellbrush``, ``tintbrush``, ``terraintools``) change them, ``groundedit`` writes the ground edits of a vanilla
island, ``snapping``, ``footprints``, ``placeables``, ``slotkinds``, ``slotlinks`` and ``islandgrids`` are the rules
of what stands where, ``islandgroups``, ``islandmeta`` and ``islandplaces`` describe islands for lists, and
``blankisland`` makes an empty one. This package imports no window, tool or application of the island editor
(``editor/``): the editor builds on it.
"""
