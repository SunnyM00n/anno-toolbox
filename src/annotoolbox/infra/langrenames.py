"""The language ids that were renamed, so a person's own translation (a file in the override folder) of an old id still
reaches the id that replaced it.

``RENAMED`` maps an old id to the id that replaced it. A rename of an id that a user's file may hold adds one row here
(a row is never removed); ``carried(sections)`` applies the table to a file's sections and is safe to apply again (an
entry already under the new id is kept, the old one dropped). It is the one step of the user's language files
(``suite/carry/formats.py``, kind ``userlang``).
"""

from __future__ import annotations

RENAMED: dict[str, str] = {}


def carried(sections: dict[str, dict]) -> dict[str, dict]:
    """``sections`` with every renamed id moved to its new name (and section: an id is filed under its first part)."""
    if not RENAMED:
        return sections
    out: dict[str, dict] = {}
    moved: list[tuple[str, str, object]] = []
    for section, entries in sections.items():
        if not isinstance(entries, dict):
            out[section] = entries
            continue
        out[section] = {}
        for ident, text in entries.items():
            new = RENAMED.get(str(ident), str(ident))
            if new == ident:
                out[section][ident] = text
            else:
                moved.append((new.split(".", 1)[0], new, text))
    for section, new, text in moved:  # an entry already under the new id (a newer translation) wins
        out.setdefault(section, {}).setdefault(new, text)
    return {section: entries for section, entries in out.items() if entries or not sections.get(section)}
