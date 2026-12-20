"""The object builder, the suite's Objects app: a model config of any game edited
as a tree of its parts, each part's fields, the viewer's 3D view following every edit, the sequences on a
timeline, the info file's boxes and areas and the feedback's dummies over the view - and saved into the project as a
new file, a replacement or a ModOps patch. Plan: docs/tool-suite.md section 23; user's guide docs/apps/object-builder.md.

``objwindow`` is the window (``CObjectWindow``, ``run``); the open object (``objdoc``, its files as ``models.cfg.cfgdoc``
documents, one undo stack) is the model kit's; ``objtree`` the tree, ``objprops`` the property editor, ``timeline`` the
sequence editor, ``shapes`` and ``overlay`` what is
drawn over the view; ``writeback`` the three ways to save and the save dialog, ``projectpart`` the project's share;
``figuremenu`` the walking figures of the feedback file in the view, ``feedbackline`` its loops on a timeline;
``exportmenu`` File > Export (the assembled object as one glTF, or with its files) and ``objexport`` what it exports.
"""
