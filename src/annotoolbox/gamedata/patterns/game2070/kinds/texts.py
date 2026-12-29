"""The text kinds of 2070's asset sheet: the assets that hold a text, a tooltip or a voice line's text.

2070 keeps most of its texts as assets keyed by GUID (docs/reference/asset-patterns.md, "Anno 2070"); the tooltips and the mail bodies are
composed from them.
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "texts"

KINDS = (
    kind(
        "text-line",
        AREA,
        "a text line of the game, the interface, a character, an item, a quest or a buff",
        "Standard Text",
        "Asset Text",
        "GUI Text",
        "CharacterText",
        "ItemText",
        "News Text",
        "QuestText",
        "Buff Text",
    ),
    kind(
        "text-tooltip",
        AREA,
        "a tooltip: the build menu's, the info layer's, a reward's",
        "Tooltip Text Titled",
        "Building Menu Tooltip Ornamental",
        "Building Menu Tooltip Chain Ornamental",
        "Building Menu Tooltip Chain",
        "Building Menu Tooltip Public",
        "Infolayer Standard Tooltip",
        "Reward Info Bonus Content",
    ),
    kind("text-mail-body", AREA, "the body of a mail", "Mail Body", "Mail Body World Event"),
    kind("text-character-audio", AREA, "the voice lines of a character", "Character Audio"),
)
