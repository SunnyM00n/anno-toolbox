"""The ``ImageSizeInfo`` component: the size of the picture ``DynamicImageID`` names. Start at ``KIND``; the sizes
come from the game's image files (``sizes``), a picture none of them names is left unknown.
"""

from __future__ import annotations

import weakref

from ...formats import phoenixfields
from .core import SComponentKind, SComponentView

IMAGE_SIZE_INFO_GUID = "55991642"
DYNAMIC_ID, IMAGE_SIZE = 0x778E7800, 0x79E541DE
_g_sizes: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # files -> {picture path: size}


def normal(path: str) -> str:
    """A picture path as the sizes are keyed: slashes forward, lower case, without the ``game/`` prefix."""
    return path.replace("\\", "/").lower().removeprefix("game/")


def reset() -> None:
    """Forget the sizes read, for a changed set of image files."""
    _g_sizes.clear()


def sizes(files) -> dict[str, tuple[float, float]]:
    """Each picture path an image file names -> that file's ``Size`` (in the 1080 reference)."""
    if files not in _g_sizes:
        found: dict[str, tuple[float, float]] = {}
        for entry in files.of_kind("IM"):
            root = files.root(entry.key)
            path = phoenixfields.get(root, "ImageId") if root is not None else None
            size = phoenixfields.get(root, "Size") if root is not None else None
            if path and size:
                found.setdefault(normal(str(path)), (float(size[0]), float(size[1])))
        _g_sizes[files] = found
    return _g_sizes[files]


def image_size(view: SComponentView) -> tuple[float, float] | None:
    """[I] The game asks its image registry for the picture's size; the preview knows the size of the pictures an
    image file names, and keeps the declared (0, 0) for any other."""
    path = view.picture_id(DYNAMIC_ID)
    return sizes(view.scope.m_ctx.m_files).get(normal(path)) if path else None


# ``DynamicImageID`` itself reads as written or stored
KIND = SComponentKind(IMAGE_SIZE_INFO_GUID, {IMAGE_SIZE: image_size})
