"""2070's savegames (``.sww``): the archive of ``ZZZZ`` packed binary tag trees, its money, and a write that keeps
every unchanged byte.

A save is a V2.0 RDA archive of ``game2.xml``, ``save.sww``, ``stats.xml`` and two pictures; the packing, the trees
and the 24 preamble bytes the writer copies are ``docs/apps/save-editor.md``, "Anno 2070 in detail". ``read_bytes`` is the
entry; ``SSave2070.to_bytes`` writes, ``read_money`` / ``set_money`` are the one edit.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from ..infra import buildcache
from . import bintree, rda, rdawrite
from .errors import CFormatError
from .inflate import inflate

PACKED = b"ZZZZ"
PREAMBLE_KEEP = slice(520, 544)  # a u32 20 and a 20-byte value not understood: copied from the original
CREDIT_UNIT = 1024  # ``Credits`` is fixed point with ten fraction bits
PACK_LEVEL = 2  # any of 2..5 writes the game's zlib header 78 5E
MONEY_MAX = (1 << 31) - 1
LICENCE_MAX = 9999  # the game's ResourceCapacity of licences; the saves hold up to 9,274
RESIDENT_COUNT = "m_ResidentCountPerLevel"  # then the faction and level: eight int32, one per player
PLAYER_SLOTS = 8


class CSave2070Error(CFormatError):
    pass


def is_packed(raw: bytes) -> bool:
    return raw[:4] == PACKED and len(raw) >= 8


def unpack(raw: bytes, name: str = "part") -> bytes:
    """A ``ZZZZ`` part inflated; the stream ends in a sync flush, so its end is not required."""
    if len(raw) < 8:
        raise CSave2070Error(f"{name}: {len(raw)} bytes are too short for the ZZZZ header")
    (size,) = struct.unpack_from("<I", raw, 4)
    doc = inflate(raw[8:], size, CSave2070Error, name)[0]
    if len(doc) != size:
        raise CSave2070Error(f"{name}: {len(doc)} bytes inflated, the header says {size}")
    return doc


def pack(doc: bytes) -> bytes:
    """A part in the game's shape: ``ZZZZ``, the size, a zlib stream ending in a sync flush."""
    compressor = zlib.compressobj(PACK_LEVEL)
    return PACKED + struct.pack("<I", len(doc)) + compressor.compress(doc) + compressor.flush(zlib.Z_SYNC_FLUSH)


@dataclass(frozen=True)
class SSave2070:
    """The archive's parts as stored (``raw``, in file order), the trees of the packed ones, the original file."""

    raw: dict[str, bytes]
    trees: dict[str, bintree.STree]
    original: bytes
    changed: frozenset[str] = field(default_factory=frozenset)

    def with_trees(self, changed: dict[str, bintree.STree]) -> SSave2070:
        return SSave2070(self.raw, {**self.trees, **changed}, self.original, self.changed | set(changed))

    def _part(self, name: str, raw: bytes) -> bytes:
        """The stored bytes of a part: as read, unless its tree no longer writes the document that was read."""
        if name not in self.changed:
            return raw
        doc = bintree.write(self.trees[name])
        return raw if doc == unpack(raw, name) else pack(doc)

    def to_bytes(self) -> bytes:
        """The original when no part's tree differs from what was read (also after an edit to the same value); else
        the archive anew with the changed parts packed, the preamble's kept bytes copied in."""
        parts = {part_name: self._part(part_name, raw) for part_name, raw in self.raw.items()}
        if parts == self.raw:
            return self.original
        out = bytearray(rdawrite.write_v20(parts, 0, flags=0))
        out[PREAMBLE_KEEP] = self.original[PREAMBLE_KEEP]
        return bytes(out)


def read_bytes(data: bytes, name: str = "save") -> SSave2070:
    try:
        archive = rda.CRdaArchive.from_bytes(data, name)
        raw = archive.read_all()
    except rda.CRdaError as e:
        raise CSave2070Error(f"{name}: not a savegame ({e})") from None
    if "save.sww" not in raw:
        raise CSave2070Error(f"{name}: no save.sww in the archive")
    if archive.version.name != "2.0":
        raise CSave2070Error(f"{name}: an RDA {archive.version.name} archive, 2070 writes 2.0")
    trees = {}
    for part, body in raw.items():
        if is_packed(body):
            doc = unpack(body, part)
            if bintree.is_bintree(doc):
                trees[part] = bintree.read(doc)
    if "save.sww" not in trees:
        raise CSave2070Error(f"{name}: save.sww is no packed binary tag tree")
    return SSave2070(raw, trees, data)


def write(save: SSave2070, path: str | Path) -> None:
    """Whole or not at all (a temporary file beside the target, read back, then renamed into place)."""
    path = Path(path)
    data = save.to_bytes()
    back = read_bytes(data, str(path))
    if any(bintree.write(back.trees[part_name]) != bintree.write(tree) for part_name, tree in save.trees.items()):
        raise CSave2070Error(f"{path}: the written save does not read back the same")
    buildcache.write_atomic(path, data)


# The player and the money


def participants(tree: bintree.STree) -> list:
    """The player records of ``save.sww``'s ``m_GameEngine/m_Players`` that hold one (``hasValue`` 1)."""
    found = tree.path("SaveGame/m_GameEngine/m_Players")
    return [i for i in (found.children if found else []) if i.value("hasValue") == "1"]


def human_participant(save: SSave2070) -> int:
    """The player the save was made by (``m_CurPlayerID``)."""
    engine = save.trees["save.sww"].path("SaveGame/m_GameEngine")
    if engine is None:
        raise CSave2070Error("save.sww has no m_GameEngine")
    return engine.int("m_CurPlayerID")


def _resource(save: SSave2070, participant: int, name: str):
    """The text node of a player's ``m_Resource`` entry (``Credits``, ``Licences``), None where the record has none."""
    for participant_node in participants(save.trees["save.sww"]):
        if participant_node.int("m_PlayerID", -1) == participant:
            node = participant_node.path(f"m_Resource/{name}")
            return node if node is not None and node.text is not None else None
    raise CSave2070Error(f"the save has no participant {participant}")


def _credits(save: SSave2070, participant: int):
    node = _resource(save, participant, "Credits")
    if node is None:
        raise CSave2070Error(f"the save has no credits of participant {participant}")
    return node


def read_money(save: SSave2070, participant: int | None = None) -> int:
    """The player's whole credits (the stored value is credits times 1,024)."""
    node = _credits(save, human_participant(save) if participant is None else participant)
    return int(node.text) // CREDIT_UNIT


def read_licences(save: SSave2070, participant: int) -> int | None:
    """The player's whole licences (stored times 1,024 like credits), None for a player whose record has none."""
    node = _resource(save, participant, "Licences")
    return None if node is None else int(node.text) // CREDIT_UNIT


def set_licences(save: SSave2070, amount: int, participant: int) -> SSave2070:
    """The player's licences, 0 to the game's cap (``LICENCE_MAX``); the fraction the save holds is kept."""
    if not 0 <= amount <= LICENCE_MAX:
        raise CSave2070Error(f"licences {amount} are outside 0..{LICENCE_MAX}")
    edited = copied(save)
    node = _resource(edited, participant, "Licences")
    if node is None:
        raise CSave2070Error(f"the save has no licences of participant {participant}")
    node.text = str(amount * CREDIT_UNIT + int(node.text) % CREDIT_UNIT)
    return edited


def copied(save: SSave2070) -> SSave2070:
    """``save`` with a copy of ``save.sww``'s tree marked changed: an edit works on the copy, the original stays."""
    return save.with_trees({"save.sww": bintree.read(bintree.write(save.trees["save.sww"]))})


def set_money(save: SSave2070, amount: int, participant: int | None = None) -> SSave2070:
    """The player's credits; the human's also go into the load list's ``GoldAmount`` (``stats.xml``)."""
    participant = human_participant(save) if participant is None else participant
    if not 0 <= amount * CREDIT_UNIT <= MONEY_MAX:
        raise CSave2070Error(f"money {amount} is outside 0..{MONEY_MAX // CREDIT_UNIT}")
    edited = copied(save)
    node = _credits(edited, participant)
    node.text = str(amount * CREDIT_UNIT + int(node.text) % CREDIT_UNIT)
    if participant == human_participant(save) and "stats.xml" in save.trees:
        stats = bintree.read(bintree.write(save.trees["stats.xml"]))
        gold = stats.path("GameStats/GoldAmount")
        if gold is not None and gold.text is not None:
            gold.text = str(amount)
            edited = edited.with_trees({"stats.xml": stats})
    return edited


# What the interface shows of a game


def _node(save: SSave2070, path: str):
    found = save.trees["save.sww"].path(path)
    if found is None:
        raise CSave2070Error(f"save.sww has no {path}")
    return found


def resident_tables(island):
    """``(level, counts)`` of each table of an island's ``ResidentLevels``: the faction and level, and one count per
    player; None for a table of another size."""
    levels = island.find("ResidentLevels")
    for node in levels.children if levels is not None else []:
        if node.name.startswith(RESIDENT_COUNT):
            data = node.data or b""
            is_whole = len(data) == 4 * PLAYER_SLOTS
            counts = struct.unpack(f"<{PLAYER_SLOTS}i", data) if is_whole else None  # pattern: ok (length checked)
            yield node.name.removeprefix(RESIDENT_COUNT), counts


def read_residents(save: SSave2070, participant: int | None = None) -> dict[str, int]:
    """The player's residents by population level (``Ecos1``), added up over the islands; ruins and the total are left
    out."""
    player = human_participant(save) if participant is None else participant
    if not 0 <= player < PLAYER_SLOTS:
        raise CSave2070Error(f"player {player} holds no residents table")
    out: dict[str, int] = {}
    for island in _node(save, "SaveGame/WorldConfig/Islands").children:
        for level, counts in resident_tables(island) if island.name == "v" else ():
            if level.endswith("Ruin") or level == "TotalResidents":
                continue
            if counts is None:
                raise CSave2070Error(f"{RESIDENT_COUNT}{level} is not {PLAYER_SLOTS} numbers")
            out[level] = out.get(level, 0) + counts[player]
    return out


def read_intermediate_levels(save: SSave2070, participant: int | None = None) -> list[str]:
    """The intermediate levels the save marks as reached by the player (``m_IntermediateLevels``)."""
    player = human_participant(save) if participant is None else participant
    for record in participants(save.trees["save.sww"]):
        found = record.find("m_IntermediateLevels") if record.int("m_PlayerID", -1) == player else None
        if found is not None:
            return [node.name for node in found.children if node.text == "1" and node.name != "NoIntermediate"]
    raise CSave2070Error(f"the save has no m_IntermediateLevels of player {player}")


def _owned(save: SSave2070, participant: int | None):
    """The player's objects. A record without ``m_PlayerID`` is player 0's [I]: others name their owner."""
    player = human_participant(save) if participant is None else participant
    objects = _node(save, "SaveGame/m_GOPManager/Objects/Handle/Objects").children
    return [thing for thing in objects if thing.int("m_PlayerID", 0) == player]


def read_ship_count(save: SSave2070, participant: int | None = None) -> int:
    return sum(thing.find("Ship") is not None for thing in _owned(save, participant))


def read_stopped(save: SSave2070, guid: int, participant: int | None = None) -> list[bool]:
    """Of each of the player's producers of the asset ``guid``, whether its production is stopped
    (``m_ProductionStopped``; [I] a producer without the field runs)."""
    found = []
    for thing in _owned(save, participant):
        producer = thing.find("Factory") or thing.find("Farm") if thing.int("m_GUID", -1) == guid else None
        if producer is not None:
            found.append(producer.value("m_ProductionStopped") == "1")
    return found


def is_diplomacy_active(save: SSave2070) -> bool:
    """The game's own flag of the menu bar's diplomacy button."""
    node = _node(save, "SaveGame/m_GameEngine/m_activationManager")
    value = node.value("m_diplomacymenuButtonActive")
    if value is None:
        raise CSave2070Error("save.sww has no m_diplomacymenuButtonActive")
    return value == "1"
