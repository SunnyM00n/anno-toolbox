"""The asset editor: a game's assets in a tree, each one's values in a form made from the game's schema, edits kept
as a change set and written as a mod for the mod loader or as the game's own files. Plan: ``docs/tool-suite.md``.

``gamedata.assets.assetgame`` opens a game (with ``gamefiles``, ``schema``, ``assetindex``, ``assetdoc``, ``values``,
``changeset`` and ``xmltree``: shared with the apps that read names from the assets, as are ``modops`` (a change set
written as a mod) and ``modimport`` (a mod's ModOps read into one); ``native`` writes a change set out, ``checks``
checks it, ``compare`` diffs it and finds an asset's users, ``balancing`` is the table view's data and the CSV
files; ``projectpart`` is the editor's share of a project's mod (``suite.project.project``).
The window: ``assetwindow`` (the tree, the tabs), ``assetform`` (the generated form).
"""
