"""The UI engine core: Phoenix UI files read, composed, bound and placed as draw items and hit areas, without Qt.

The UI editor (``uiedit``) and other checks (``ui``) both place through it, into ``uicore``'s draw list.
Start at ``layout`` (every widget placed as a frame) and ``uifiles`` (the game's UI files).
docs/ui/phoenix-engine.md is the plan, docs/apps/ui-editor.md the user's guide, "Modules of uiengine" in docs/modules.md
the full module list. The parts:

- Files and data: ``uifiles``, ``library``, ``fields``, ``gamedata`` / ``gameplans`` (what the installed game fills
  in), ``previewdefaults`` (what the preview assumes), ``uidoc`` (the open file)
- Tree and bindings: ``elements``, ``operators`` / ``enumoperators``, ``bindings``, ``scope``, ``openingevents``, ``animations``
- Placing: ``layout``, ``layoutrules``, ``arrange``, ``listlayout`` / ``listplacing``, ``positions``, ``labels``,
  ``textmetrics`` / ``textmarkup``, ``pictures``, ``scenestack``, ``windowshapes`` (the game windows); the 2D
  maths, the colour rule, the line breaker and the checks' rules are ``uicore``'s
- Written: ``docwrite`` (a transfer document as a widget file and image assets)
- Checks: ``framecheck`` (a placed file's texts past their box, pictures past the frame, pieces over each other)
- Play and live values: ``playstate``, ``playinput``, ``focus``, ``valuesource``
- Pixels: ``glyphcover`` / ``glyphfaces`` (text from its glyph curves), ``effects`` (the widget effects)

Nothing here imports Qt or ``uiedit``.
"""
