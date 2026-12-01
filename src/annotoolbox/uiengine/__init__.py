"""The UI engine core: Phoenix UI files read, composed, bound and placed as draw items and hit areas, without Qt.

The UI editor (``uiedit``) and the converter's checks (``ui``) both place through it. Start at ``layout`` (every widget
placed as a frame), ``uifiles`` (the game's UI files) and ``interfaces`` (the metrics and canvas seams).
docs/ui/phoenix-engine.md is the plan, docs/ui-editor.md the user's guide, the README's "Modules of uiengine" the
full module list. The parts:

- Files and data: ``uifiles``, ``library``, ``fields``, ``gamedata`` / ``gameplans`` (what the installed game fills
  in), ``previewdefaults`` (what the preview assumes), ``uidoc`` (the open file)
- Tree and bindings: ``elements``, ``operators`` / ``enumoperators``, ``bindings``, ``scope``, ``animations``
- Placing: ``layout``, ``layoutrules``, ``matrices``, ``arrange``, ``listlayout``, ``labels``, ``textmetrics`` /
  ``textmarkup``, ``pictures``, ``scenestack`` (a state's scenes, offline), ``windowshapes`` (the game windows)
- Checks: ``framecheck`` (a placed file's texts past their box, pictures past the frame) / ``overlapcheck``
- Play and live values: ``playstate``, ``playinput``, ``focus``, ``valuesource``, ``motionseries``
- Pixels: ``lightspace`` (the shader's colour rule), ``glyphcover`` / ``glyphfaces`` (text from its glyph curves),
  ``pixelcompare`` (the engine's picture against the game's screenshot), ``gpubatch`` (a frame for the GPU)
- ``interfaces``: ``IMetrics`` (what a text takes) and ``ICanvas`` (what a frame is drawn through)

Nothing here imports Qt or ``uiedit``.
"""
