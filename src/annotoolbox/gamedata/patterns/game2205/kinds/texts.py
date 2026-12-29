"""The text kinds of 2205's asset sheet: a text line is an asset of the ``Text`` template."""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "texts"

KINDS = (
    kind("text-line", AREA, "a text line (the words are in texts_<language>.xml)", "Text"),
    kind("text-pool", AREA, "a pool of texts a speaker picks from", "TextPool"),
    kind("text-no-loca", AREA, "a text that is not localised", "NoLocaText"),
)
