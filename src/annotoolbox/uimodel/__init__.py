"""What the UI tools share above drawing: the neutral records, curves and protocols every UI source maps to.

``uicore`` is the placed frame; this package is the editing view (``IUiDocument``) and the transfer model (``SUiDoc``)
over each source's own document, with no engine, no editor and no Qt. docs/ui/source-layers.md is the design. The parts:

- ``roles``: the element vocabulary (117's kind names); ``values``: value kinds and units
- ``curves``: one easing library (Widget Library names, 2070's curves and handle curves over it)
- ``evidence``: provenance and the grade of a mapped value; ``records``: nodes, properties, states, motions, bindings,
  resources, scenes and the transfer model ``SUiDoc``
- ``sources``: the registry of UI sources (``SUiSource``), filled by the Toolbox's composition
- ``transfer``: an open document read whole into ``SUiDoc``
- ``edit``: the edit operations a source declares; ``protocols``: ``IUiDocument``, ``IPlaySession``, ``IHitArea``
"""
