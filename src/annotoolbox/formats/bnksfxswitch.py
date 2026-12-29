"""A sound-effect Switch container read whole and written from nothing (bank version 172).

The plain Wwise Switch container (the music switch, ``bnkswitch``, decides by a tree): the group it follows, the child
list, what each value plays and the play settings. ``read_sfx_switch`` and ``render_sfx_switch`` round-trip a shipped
one byte for byte; ``sfx_switch`` makes one under a parent from a donor node base. The layout: docs/sound/bank-objects.md
"The SFX switch container" (511 of the 117 install's 521 read exactly; ten have a node base ``parse_node_base`` cannot).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from . import bnk, bnksfx
from .bnk import CBnkError
from .bnkgraph import SWITCH
from .bnkmusic import CReader
from .errors import CFormatError

NO_PLAY_SETTING = (0, 0, 0)  # flags, fade-out ms, fade-in ms: what a container we write gives each child


class CNodeBaseUnread(CFormatError):
    """A shipped container whose node base ``bnksfx.parse_node_base`` does not cross (ten of 117's 521): it is refused,
    never rewritten; our own containers are made from a donor node base and read back."""


@dataclass
class SSfxSwitch:
    """A Switch container: ``is_state_group`` the kind of group it follows, ``branches`` per group value the children it
    plays, ``settings`` the play settings in the file's order: (node id, flags, fade-out ms, fade-in ms). A shipped
    container lists one per child and sometimes others (flags seen: 0, 2, 3)."""

    base: bnksfx.CNodeBase
    is_state_group: bool
    group: int
    default: int
    children: list[int]
    branches: dict[int, list[int]] = field(default_factory=dict)
    settings: list[tuple[int, int, int, int]] = field(default_factory=list)
    is_continuous: bool = False


def read_sfx_switch(hirc_object: bnk.SHircObject) -> SSfxSwitch:
    """The whole Switch container; ``ValueError`` for another object, a cut payload or bytes after the last setting,
    ``CNodeBaseUnread`` (a ``ValueError``) for a node base that is not read."""
    if hirc_object.type != SWITCH:
        raise CBnkError(f"object {hirc_object.id} is no Switch container")
    try:
        base, end = bnksfx.parse_node_base(hirc_object.payload)
    except ValueError as error:
        raise CNodeBaseUnread(f"Switch container {hirc_object.id}: its node base is not read ({error})") from error
    reader = CReader(hirc_object.payload)
    reader.m_pos = end
    kind, group, default, continuous = reader.u8(), reader.u32(), reader.u32(), reader.u8()
    children = [reader.u32() for _ in range(reader.u32())]
    branches = {}
    for _ in range(reader.u32()):
        value = reader.u32()
        branches[value] = [reader.u32() for _ in range(reader.u32())]
    settings = [(reader.u32(), reader.u8(), reader.s32(), reader.s32()) for _ in range(reader.u32())]
    if reader.m_pos != len(hirc_object.payload) or kind > 1:
        raise CBnkError(f"Switch container {hirc_object.id} does not end where its layout does")
    return SSfxSwitch(base, bool(kind), group, default, children, branches, settings, bool(continuous))


def render_sfx_switch(switch: SSfxSwitch, object_id: int) -> bnk.SHircObject:
    """The object of ``switch``: the node base, the group, the children, the value table and the play settings."""
    unknown = {node for nodes in switch.branches.values() for node in nodes} - set(switch.children)
    if unknown:
        raise CBnkError(f"the Switch container plays {sorted(unknown)} that are not its children")
    out = switch.base.render() + struct.pack(
        "<BIIBI", switch.is_state_group, switch.group, switch.default, switch.is_continuous, len(switch.children)
    )
    out += b"".join(struct.pack("<I", child) for child in switch.children)
    out += struct.pack("<I", len(switch.branches))
    for value, nodes in switch.branches.items():
        out += struct.pack("<II", value, len(nodes)) + b"".join(struct.pack("<I", node) for node in nodes)
    out += struct.pack("<I", len(switch.settings))
    out += b"".join(struct.pack("<IBii", *setting) for setting in switch.settings)
    return bnk.SHircObject(SWITCH, object_id, out)


def sfx_switch(
    donors: bnksfx.SDonors,
    object_id: int,
    parent: int,
    group: int,
    default: int,
    branches: dict[int, list[int]],
    *,
    is_state_group: bool = False,
    is_continuous: bool = False,
) -> bnk.SHircObject:
    """A Switch container under ``parent`` that follows ``group``: it plays the children listed for the group's current
    value, and ``default``'s while the value has no row. The children are the nodes of ``branches``, each once, in the
    order of the first row that names them, each with ``NO_PLAY_SETTING``; the node base is the donor Random
    container's, with no properties. ``is_continuous``: the container follows a change of the group while it plays."""
    base = bnksfx.CNodeBase(**vars(donors.ranseq))
    base.m_props, base.m_ranged = {}, {}
    base.m_parent = parent
    children: list[int] = []
    for node in (node for nodes in branches.values() for node in nodes):
        if node not in children:
            children.append(node)
    settings: list[tuple[int, int, int, int]] = [(child, *NO_PLAY_SETTING) for child in children]
    switch = SSfxSwitch(base, is_state_group, group, default, children, branches, settings, is_continuous)
    return render_sfx_switch(switch, object_id)
