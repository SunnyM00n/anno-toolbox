"""Rule 20 of the build rules (B5): the data providers the scene build must resolve.

``provider_lines(root, info)`` holds each data provider (a ``DataProviderContainer``) of a file against what the engine
resolves while it builds the scene: a provider with no step of the item or element mode (3, 4) is resolved at once, and
one that does not resolve leaves its instance without a property array, so the first binding reads through nothing and
the game stops (a crash seen in the game, not a message). It returns text lines.
"""

from __future__ import annotations

from ..formats import phoenixedit
from .fileinfo import CFileInfo

DATA_PROVIDERS, STEPS = "8fda299c", "15a30137"
MODE_COUNT = 6  # 0 an instance, 1 the widget itself, 2 an animation, 3 the item, 4 the element, 5 a group
INSTANCE, ANIMATION, GROUP = 0, 2, 5
LATER = (phoenixedit.ITEM, phoenixedit.ELEMENT)  # the modes a provider is resolved with later (per element)
# the widget type of a list's data source item: 117's 38 templates of it use only the modes 1, 3 and 4 [M]
DATA_SOURCE_ITEM = bytes.fromhex("64ff1d042186b140aebf8b84555a3219")
WIDGET_TYPE = "WidgetType"


def _steps(provider: dict) -> list[tuple[int, bytes | None]]:
    out = []
    for step in phoenixedit.objects(provider, STEPS):
        mode = phoenixedit.get_entry(step, "DataMode")
        reference = phoenixedit.get_entry(step, "b25f63de")
        guid = reference["raw"][5:21] if reference is not None and len(reference["raw"]) >= 21 else None
        out.append((int.from_bytes(mode["raw"][:4], "little") if mode is not None else 0, guid))
    return out


def widget_type(root: dict) -> bytes | None:
    """The GUID (16 bytes) of the root's widget type, or None."""
    entry = phoenixedit.get_entry(root, WIDGET_TYPE)
    return entry["raw"][5:21] if entry is not None and len(entry["raw"]) >= 21 else None


def provider_lines(root: dict, info: CFileInfo) -> list[str]:
    """The providers of the file that the scene build cannot resolve, or that 117's data source items never use: a mode
    past 5; a first step of an instance or a group that is no instance of the file; an animation or a group the file lacks; any
    step of an instance or a group in a file of the data source item type."""
    is_item = widget_type(root) == DATA_SOURCE_ITEM
    guids = {node["guid"] for node in phoenixedit.walk(root) if node.get("guid")}
    out = []
    for number, provider in enumerate(phoenixedit.objects(root, DATA_PROVIDERS)):
        steps = _steps(provider)
        modes = [mode for mode, _ in steps]
        if any(mode >= MODE_COUNT for mode in modes):
            out.append(f"data provider {number}: the data mode {max(modes)} is none the game knows (0 to 5)")
            continue
        if is_item and any(mode in (INSTANCE, GROUP) for mode in modes):
            out.append(
                f"data provider {number}: a step of an instance or a group in a data source item file; 117's"
                " items reach theirs through the item (mode 3) and the scene build does not resolve this one"
            )
            continue
        if any(mode in LATER for mode in modes) or not steps:
            continue  # resolved later, once the element is known
        mode, guid = steps[0]
        if mode == INSTANCE and guid not in info.m_instances:
            out.append(f"data provider {number}: its first step names no instance of the file")
        elif mode in (ANIMATION, GROUP) and guid not in guids:
            out.append(f"data provider {number}: its animation or group is none of the file's")
    return out
