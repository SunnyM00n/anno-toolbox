"""The text editor: a game's texts in two languages side by side, a translation made and checked, written into a project
as the game reads it (ModOps for 117 and 1800, whole text files for the others).

Start at ``textwindow.CTextWindow`` (the Toolbox's Texts app). The parts, each one job (no Qt unless said):

- ``gamedata.texts`` (shared): ``textfiles``, ``texttable`` (a game's languages as tables), ``editfile`` (the project's
  work on disk), ``render`` (what the edits become as files), ``texttokens`` (the placeholders) and ``checks``
  (placeholders, markup, line breaks and length of a translation)
- ``textdoc``: the open game, the edits, their status, the filters
- ``glossary``: the game's terms and the person's
- ``exchange``: CSV, XLIFF 1.2 and PO read and written, and applied to the project
- ``projectpart``: the project's share of a mod
- ``rowsmodel``, ``detailpanel``, ``textwindow``: the window (Qt)

docs/apps/text-editor.md is the user's guide and the format notes, docs/tool-suite.md section 27 the design.
"""
