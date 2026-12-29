"""A music switch container read whole and written from nothing (bank version 172).

``parse_switch`` reads the container (children, transition rules, the groups it follows, the decision tree) into
``SMusicSwitch``; ``render_switch`` writes it back (a read container renders byte for byte). ``build_tree`` makes the
decision tree of a set of (state path, node) leaves, children sorted by their key as the engine searches them.
``bnkmusic`` reads the tree's leaves and the rules; the layouts: docs/sound/bank-objects.md "Music".
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from . import bnkmusic as bm
from .bnk import CBnkError, SHircObject

TREE_NODE = 12  # bytes of a decision tree node
WEIGHT, PROBABILITY = 50, 100  # a node's weight and probability: the defaults of an authored tree
ANY_STATE = 0  # the key of a branch that answers every state value of its group


@dataclass
class SMusicSwitch:
    """A music switch container: ``group_ids`` are the state or switch groups, one per tree level; ``group_types``
    their kinds (one byte each); ``tree`` the decision tree; ``after`` the bytes behind it (none in the shipped
    containers read)."""

    id: int
    flags: int
    base_params: bytes
    children: list[int]
    meter: bm.SMeterInfo
    stingers: bytes
    rules: list[bm.STransRule]
    is_continue: int
    group_ids: list[int]
    group_types: bytes
    mode: int
    tree: bytes
    after: bytes = field(default=b"")


def parse_switch(hirc_object: SHircObject) -> SMusicSwitch:
    """The whole music switch container; ``ValueError`` for another object or a cut payload."""
    if hirc_object.type != bm.MUSIC_SWITCH_CNTR:
        raise CBnkError(f"object {hirc_object.id} is no MusicSwitchCntr")
    reader = bm.CReader(hirc_object.payload)
    flags = reader.u8()
    base = bm.skip_node_base(reader)
    children = [reader.u32() for _ in range(reader.u32())]
    meter = bm.read_meter(reader)
    stingers = struct.pack("<I", count := reader.u32()) + reader.take(24 * count)
    rules = bm.parse_trans_rules(reader)
    is_continue = reader.u8()
    group_ids = [reader.u32() for _ in range(reader.u32())]
    group_types = reader.take(len(group_ids))
    size = reader.u32()
    mode = reader.u8()
    tree = reader.take(size)
    after = hirc_object.payload[reader.m_pos :]
    return SMusicSwitch(
        hirc_object.id, flags, base, children, meter, stingers, rules, is_continue, group_ids, group_types, mode, tree, after
    )  # fmt: skip


def render_switch(switch: SMusicSwitch) -> SHircObject:
    """The container as a bank object."""
    out = struct.pack("<B", switch.flags) + switch.base_params
    out += struct.pack("<I", len(switch.children)) + b"".join(struct.pack("<I", child) for child in switch.children)
    out += bm.write_meter(switch.meter) + switch.stingers + bm.render_trans_rules(switch.rules)
    out += struct.pack("<BI", switch.is_continue, len(switch.group_ids))
    out += b"".join(struct.pack("<I", group) for group in switch.group_ids) + switch.group_types
    out += struct.pack("<IB", len(switch.tree), switch.mode) + switch.tree + switch.after
    return SHircObject(bm.MUSIC_SWITCH_CNTR, switch.id, out)


def build_tree(leaves: list[tuple[list[int], int]], depth: int) -> bytes:
    """The decision tree of ``leaves`` ((one state or switch id per group, the node id; 0: nothing plays), all of
    ``depth`` ids). The root is node 0; the children of a node lie together, sorted by key, level by level."""
    if depth < 1 or any(len(path) != depth for path, _node in leaves):
        raise CBnkError(f"every leaf needs {depth} ids")
    nodes: list[tuple[int, int, int]] = [(0, 0, 0)]  # (key, first child or audio node, child count)
    level: list[tuple[int, list[tuple[list[int], int]]]] = [(0, leaves)]  # (index in nodes, the leaves below it)
    for step in range(depth):
        following = []
        for index, below in level:
            keys = sorted({path[step] for path, _node in below})
            first = len(nodes)
            nodes[index] = (nodes[index][0], first, len(keys))
            nodes.extend((key, 0, 0) for key in keys)
            for offset, key in enumerate(keys):
                following.append((first + offset, [(path, node) for path, node in below if path[step] == key]))
        level = following
    for index, below in level:
        picked = {node for _path, node in below}
        if len(picked) != 1:
            raise CBnkError(f"the path {below[0][0]} reaches {len(picked)} different nodes")
        nodes[index] = (nodes[index][0], picked.pop(), 0)
    out = b""
    for key, target, count in nodes:
        if count:
            out += struct.pack("<IHHHH", key, target, count, WEIGHT, PROBABILITY)
        else:
            out += struct.pack("<IIHH", key, target, WEIGHT, PROBABILITY)
    return out
