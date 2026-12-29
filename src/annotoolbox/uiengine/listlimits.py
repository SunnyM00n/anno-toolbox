"""The longest lists 117 ships in one widget file: the sizes the build rules keep a written file to.

``LONGEST`` holds the lists counted by ``lengths``; ``LONGEST_CUSTOM`` and ``LONGEST_END`` the most custom property
containers and the highest binding end; ``SHIPPED`` every list a written file is cut to. They are no limit of the game.
"""

from __future__ import annotations

from ..formats import phoenixedit

# 117's longest list of each kind over its 4,826 widget files (counted from the files)
LONGEST = {
    "WidgetInstances": 52,
    "PropertyContainers": 284,
    "DataBinderInstances": 381,
    "DataProviderContainers": 63,
}
# 117's most custom property containers and highest binding end in one file (the same 4,826 files)
LONGEST_CUSTOM, LONGEST_END = 183, 511
SHIPPED = {**LONGEST, "CustomPropertyContainers": LONGEST_CUSTOM, "BindingEnd": LONGEST_END}


def lengths(root: dict) -> dict[str, int]:
    """The length of each list kind of ``LONGEST`` in one decoded file."""
    return {kind: len(phoenixedit.objects(root, kind)) for kind in LONGEST}
