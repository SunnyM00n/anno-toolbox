"""A game's texts as the apps share them: the text files read with the places of their entries, a game's languages as
tables, the project's text edits on disk, and what the edits become as files.

``textfiles`` reads and writes one text file (byte for byte when nothing changed); ``texttable`` a game's languages and
one language as a table; ``editfile`` the project's work on disk (``text-edits/<game>.json``); ``render`` the files the
edits become (ModOps for 117 and 1800, whole files for the others). No Qt. The text editor, the asset editor and the
translation window use them without importing each other.
"""
