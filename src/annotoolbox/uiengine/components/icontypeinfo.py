"""The ``IconTypeInfo`` component: ``IconType`` of the picture ``DynamicImageID`` names, read from its path. Start at
``KIND``.
"""

from __future__ import annotations

from .. import placeholders
from .core import SComponentKind, SComponentView

ICON_TYPE_INFO_GUID = "637d668b"
DYNAMIC_ID, ICON_TYPE = 0x7988CC87, 0x71BA023C
# the entries of the engine's IconType enum (docs/formats/enums-117.md)
NONE, ICON_2D, ICON_3D, PORTRAIT = 0x5FF6E7F5, 0x5F721245, 0x5C5B5B81, 0x524EF7DF


def classify(path: str) -> int:
    """A picture path's icon type: ``portraits`` first, then ``2d``, then ``3d``, else none."""
    low = path.replace("\\", "/").lower()
    for word, entry in (("portraits", PORTRAIT), ("2d", ICON_2D), ("3d", ICON_3D)):
        if word in low:
            return entry
    return NONE


def icon_type(view: SComponentView) -> int | None:
    """None for a picture the preview made up (its path says nothing) or knows no id of."""
    path = view.picture_id(DYNAMIC_ID)
    if path is None or path.startswith(placeholders.PICTURE):
        return None
    return classify(path)


# ``DynamicImageID`` itself reads as written or stored
KIND = SComponentKind(ICON_TYPE_INFO_GUID, {ICON_TYPE: icon_type})
