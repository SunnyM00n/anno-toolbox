"""``poolgroups.xml``: which dialog (frame) belongs to which compiled pool, read, and rebuilt from the game's own file
with the new frames appended to the group each names (docs/ui/old-gui-writer.md, section 2.3).

``read_pools(data)`` gives the groups, ``add_frames(data, frames)`` the new file. Shipped entries are never moved or
removed: a frame moved to another group would leave its pool.
"""

from __future__ import annotations

from .gui2070 import CGuiFileError, parse_xml
from .xmlspans import CXmlText, render_element

POOLGROUPS = "data/config/gui/menudefinitions/poolgroups.xml"


def read_pools(data: bytes) -> dict[str, list[str]]:
    """The frame names of each pool group by its name, in the file's order."""
    pools: dict[str, list[str]] = {}
    for group in parse_xml(data).findall("PoolGroup"):
        name = (group.findtext("Name") or "").strip()
        if not name:
            raise CGuiFileError("poolgroups: a PoolGroup without a Name")
        pools[name] = [(frame.findtext("Name") or "").strip() for frame in group.findall("Frame")]
    return pools


def add_frames(data: bytes, frames: dict[str, list[str]]) -> bytes:
    """``data`` with each pool group's new frames appended; ``frames`` maps a group's name to the new frame names.

    The bytes outside the new entries are the game's own. A group the file lacks raises ``CGuiFileError``."""
    document = CXmlText(data)
    groups = {}
    for span in document.m_root.children:
        name = span.child("Name")
        if span.tag == "PoolGroup" and name is not None:
            groups[document.text_of(name).strip()] = span
    for pool, names in frames.items():
        if pool not in groups:
            raise CGuiFileError(f"poolgroups: there is no pool group {pool}")
        lines = [line for name in names for line in render_element("Frame", {"Name": name}, document.m_unit)]
        if lines:
            document.append_child(groups[pool], lines)
    return document.result()
