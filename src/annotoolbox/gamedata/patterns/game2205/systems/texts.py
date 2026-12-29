"""The text system of 2205's reference sheet: the text lines, the text pools and the texts that are not localised.

Every other system names its texts by link; a flat shape (docs/system-patterns-2205.md, "What no system covers yet").
Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "texts",
        "texts",
        "The text lines, the pools a speaker picks from and the texts that are not localised",
        features=(SSelector("Text"), SSelector("TextPool"), SSelector("NoLocaText")),
        kinds=("text-line", "text-pool", "text-no-loca"),
        facts=(
            "A text line (Text, 7,184) holds a status and one text per language; the words that are shown come from the"
            " language files, and a line that still reads NO LOCA is waiting for a translation.",
            "A text pool (TextPool, 29) lists the lines a speaker picks from; a text that is not localised (NoLocaText,"
            " 22) is shown as it is.",
            "Every other system names its texts by GUID, so the asset count here says how much the game says, not how a"
            " system uses it.",
        ),
    ),
)
