"""A game's asset files as documents, shared by the asset editor and the apps that read names from them.

``assetgame`` opens a game (``open_installed``); ``gamefiles`` its layout and files, ``origins`` the layers of a value,
``assetindex`` the index by GUID, ``schema`` the schema, ``assetdoc`` a document of one asset file with its
``xmltree``, ``changeset`` the edits as a mod's files, ``descriptions``, ``game1701``, ``values`` and ``visibility``
the readers of what an asset shows; ``modops`` writes a change set as a mod, ``modimport`` reads a mod into one
(``assetdiff`` the per-asset part), ``archiveimport`` an archive mod. Stateless apart from the documents opened; the edit windows stay in
``assetedit``.
"""
