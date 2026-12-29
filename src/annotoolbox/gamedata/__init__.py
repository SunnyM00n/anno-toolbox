"""A game's data as every app reads it, stateless: what the apps share instead of importing each other.

``assetmodels``: the models of a game's assets (a template's model config, its units). ``assets/``: a game's asset
files as documents - the index, the schema, the files and layers, change sets - which the asset editor edits and
the save editor reads names from. ``texts/``: a game's text files and languages. ``icons``: the icons of assets as
pictures. ``maptemplates``: the ``.a7tinfo`` record of a map template. No Qt widgets (apart from the undo stack the documents use), no app state
(``docs/toolbox-separation-design.md``, section 2.1).
"""
