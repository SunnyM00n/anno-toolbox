"""The asset viewer, the suite's Viewer app: any installed game's files (117, 1800, 2205, 2070, 1404, 1701) browsed
and shown - models in 3D with their configs' parts, materials, levels of detail, sequences and animations, textures by
channel and level, particle effects, sound banks and clips, data files. Plan and user's guide: docs/tool-suite.md
("The viewer") and docs/apps/viewer.md.

``viewerwindow`` is the window (``CViewerWindow``, ``run``). The file browser, the parts panels, the 3D view and its
renderer are the model kit's (``modelkit``: ``browser``, ``panels``, ``modelview``, ``modelrender``, ``modelscene``,
``figures`` ...); the games' own-shader passes are ``render``'s (``gamepass``, ``fxcpass``, ``forwardpass``).
The other views: ``textureview``, ``soundview`` (banks, events, music and clips: ``exporting.banks``), ``dataview``
(text, FileDB, bytes), with ``exporttools``, ``rdmpanel``, ``referencetools`` and ``effectlink``.
"""
