"""The old interface of Anno 2070, 1404 and 1701: dialogs, templates and backgrounds read, placed, drawn and inspected.

Start at ``uiedit.oldstage.COldGuiPage`` (the UI editor's page, which draws it); the parts, each one job:
- ``gui2070``: the readers of the old interface's files (dialogs, templates, backgrounds, sequences, support files)
- ``files``: the game's old interface files (dialogs, templates, backgrounds, texts, icon atlases) parsed on demand
- ``scene``: a dialog's widgets with their effective properties, texts and backgrounds
- ``placing``, ``placed`` (``tilt2070``): the layout pass, and what a painter draws of it, an effect panel's tilt
- ``designplacing``: the design-size placing a caller's builders and checks read
- ``uiedit/oldstage``, ``uiedit/oldelements`` (the UI app's): the page's Qt widgets, the stage and the element tree
- ``pictures2070``, ``backgrounds``, ``color2070``: a widget's quads in its state, the tiles, the shader's colour rule
- ``fontfaces``, ``labeltext``: the font table's faces from the game's font files; a label's text laid out
- ``richtext``, ``richmarkup``, ``richstyle``, ``richlayout``, ``richtables``, ``richbox``: the text engine: the sheet,
  the markup, the computed styles, blocks and lines, tables, and what it gives
- ``values``, ``valuesdata``, ``valuesstate``, ``valuesapply``: a dialog's values: the records, the data, the state, the writing
- ``fillplans``: what the game shows, hides and fills in each dialog (one plan per dialog; ``fillplans.registry``);
  ``reference2070``: the state the running game held at rest, which ``fillplans.referenceplan2070`` writes as fills
- ``play2070`` (``playview``), ``input2070``, ``motion2070``, ``effects2070``, ``eventscripts2070``, ``sequences2070``,
  ``curves2070``, ``cards2070``, ``tooltips2070``, ``scroll2070`` (``scrollbars2070``): Play mode and its parts
- ``guiwrite2070`` (``guiedit2070``, ``guicheck2070``, ``guiverify2070``, ``xmlspans``, ``poolgroups2070``,
  ``guifolder2070``): the dialog writer, sources only; the compiled pools are not written (docs/ui/old-gui-writer.md)
"""
