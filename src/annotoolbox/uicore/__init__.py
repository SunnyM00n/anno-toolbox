"""What the interface engines share: the draw list a placed frame is made of, its maths, colours, text and checks.

``uiengine`` (the Phoenix files) and ``guiold`` (the older games' interface) build on it and never on each other. The
package imports neither of them, no editor and no Qt. docs/ui/old-gui-engine.md section 3.6 is the design, "Modules
of uicore" in docs/modules.md the module list. The parts:

- ``drawlist``: the draw items, masks, picture references, boxes and the frame; ``textstyle``: a text's style; ``linebreak``: its lines
- ``fontcell``: a cell height's em in a font file
- ``textruns``: a text's runs of one look, where each line and picture stands
- ``picturedecode``: textures to RGBA; ``uvmap``: the part of a picture an item shows
- ``interfaces``: the metrics, picture-source, canvas and drawing-record seams; ``gpubatch``: a frame as batches
- ``maskcut``: which of an item's masks cut by shape
- ``framerules`` / ``overlapcheck``: the layout checks; ``pixelcompare``: against a screenshot
- ``valuemerge``: values from several sources; ``windows``: a game window's shape
- ``matrices``: 2D affine maps of widget units into the reference space
- ``framepick``: the design view's pick on a frame's areas (the stack under a point, the gestures, where a drop lands)
- ``lightspace``: the linear-light colour rule of the Phoenix games' interface shader
"""
