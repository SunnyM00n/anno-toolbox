"""The ``Positioning`` component: a widget that announces a named position (``ID``) as a source or reads it as a
target (``Type``); only the hippodrome race scenes use it. A shown target's ``SourcePosition`` is the first source's
pivot point in the target's parent's units; that needs both widgets' places, so ``uiengine/positions`` fills it while
the file is placed (docs/ui/117/layout.md "Positioning"). Start at ``KIND``.
"""

from __future__ import annotations

from .core import SComponentKind

POSITIONING_GUID = "693b7b16"
ID, SOURCE_POSITION, TYPE = 0x71993361, 0x74A8C191, 0x7A75F02F
INVALID_ID = 0x52467CD8  # halo.RelativePositioningID Invalid (docs/formats/enums-117.md)
# the entries of the engine's RelativePositioningType enum (docs/formats/enums-117.md)
INVALID, SOURCE, TARGET = 0x539AC491, 0x596FC8FD, 0x5272C494

KIND = SComponentKind(
    POSITIONING_GUID,
    pending="no source of the ID is placed, or the target is hidden: SourcePosition keeps the declared (0, 0, 0)",
)
