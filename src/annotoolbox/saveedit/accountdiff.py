"""Two ``accountdata.a8s`` files compared by the parts a session must not change: the account's unlocks, achievements,
hall of fame, scenario data and the counters that feed them. Settings, hints and play times may differ. A range of
GUIDs given by the caller is searched in the whole file for words that should not be there.
Start at ``compare``; ``format_report`` and ``exit_code`` make the command's answer (``save account-diff``).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from ..formats import filedb

SHOWN_BYTES = 16  # of a differing value, in the report
# The asset watcher holds the GUIDs of every asset the game loaded at its last start, so after a start of a modded game
# it lists that game's GUIDs; the save of the next plain (unmodded) start writes the list anew and clears them. Not a
# change to protect (profile-data-shim).
WATCHER_PREFIX = "/GameManager[1]/AccountManager[1]/AssetWatcher["


@dataclass(frozen=True)
class SProtected:
    """A part of the account file that must stay as it is."""

    name: str
    path: str  # from the document's root
    note: str = ""


# Rewards and account items have no node of their own in the file: the unlock states and the achievements' cached
# rewards carry them [I]. Shared on purpose, not compared: the settings, the asset watcher (hints), the language, the
# key bindings, the play times and the difficulty presets.
PROTECTED = (
    SProtected("unlocks", "GameManager/FirstPartyUnlockManager", "also the rewards and items it records"),
    SProtected("achievements", "GameManager/Achievements", "also the cached fame rewards"),
    SProtected("hall of fame", "GameManager/HallOfFameManager"),
    SProtected("scenario data", "GameManager/AccountManager/AccountScenarioData"),
    SProtected("counters", "GameManager/AccountManager/AccountStats"),
)


@dataclass
class SNodeResult:
    """One protected part: whether it is in each file and how its leaves differ."""

    part: SProtected
    in_before: bool = True
    in_after: bool = True
    added: list[str] = field(default_factory=list)  # leaf paths only in the file after
    removed: list[str] = field(default_factory=list)
    changed: list[tuple[str, bytes, bytes]] = field(default_factory=list)

    @property
    def is_changed(self) -> bool:
        return (self.in_before != self.in_after) or bool(self.added or self.removed or self.changed)


@dataclass
class SGuidHit:
    path: str
    guid: int


@dataclass
class SComparison:
    nodes: list[SNodeResult]
    guid_range: tuple[int, int] | None
    new_guids: list[SGuidHit]  # in the file after, not in the file before (not in the asset watcher)
    old_guids: list[SGuidHit]  # in both (reported, not a failure)
    watcher_guids: int = 0  # in the asset watcher of the file after: reported on a line of its own, never a failure


def leaves(node, prefix: str = "") -> dict[str, bytes]:
    """The attributes under a tag as ``path -> bytes``; a repeated name gets its occurrence number, a tag with no
    content its own empty entry, so a removed or added empty tag shows."""
    out: dict[str, bytes] = {}
    seen: dict[str, int] = {}
    for child in node.children:
        count = seen[child.name] = seen.get(child.name, 0) + 1
        path = f"{prefix}/{child.name}[{count}]"
        if isinstance(child, filedb.STag):
            out[path + "/"] = b""
            out.update(leaves(child, path))
        else:
            out[path] = child.data
    return out


def _compare_node(part: SProtected, before, after) -> SNodeResult:
    found_before, found_after = before.path(part.path), after.path(part.path)
    result = SNodeResult(part, found_before is not None, found_after is not None)
    a = leaves(found_before) if found_before is not None else {}
    b = leaves(found_after) if found_after is not None else {}
    result.removed = sorted(set(a) - set(b))
    result.added = sorted(set(b) - set(a))
    result.changed = [(path, a[path], b[path]) for path in sorted(set(a) & set(b)) if a[path] != b[path]]
    return result


def guids_in_range(root, first: int, last: int) -> list[SGuidHit]:
    """Every 4-byte aligned word of every attribute in ``first..last``, with its place. A random word lands in a
    block of a million about once in 4,000, so a hit is a lead to check, not proof; ``compare`` tells the new ones."""
    hits = []
    for path, data in leaves(root).items():
        if path.endswith("/"):
            continue
        for offset in range(0, len(data) - 3, 4):
            (word,) = struct.unpack_from("<I", data, offset)
            if first <= word <= last:
                hits.append(SGuidHit(f"{path}@{offset}", word))
    return hits


def compare(before: bytes, after: bytes, guid_range: tuple[int, int] | None = None) -> SComparison:
    """The protected parts of two account files and, with ``guid_range``, the GUIDs of that range in them; a file that
    is no FileDB raises ``filedb.CFileDBError``."""
    root_before, root_after = filedb.read(before), filedb.read(after)
    nodes = [_compare_node(part, root_before, root_after) for part in PROTECTED]
    new_hits: list[SGuidHit] = []
    old_hits: list[SGuidHit] = []
    watcher = 0
    if guid_range is not None:
        old = {(hit.path, hit.guid) for hit in guids_in_range(root_before, *guid_range)}
        for hit in guids_in_range(root_after, *guid_range):
            if hit.path.startswith(WATCHER_PREFIX):
                watcher += 1
            else:
                (old_hits if (hit.path, hit.guid) in old else new_hits).append(hit)
    return SComparison(nodes, guid_range, new_hits, old_hits, watcher)


def exit_code(result: SComparison) -> int:
    """0: every protected part unchanged and no new GUID in the range; 1: a protected change or a new GUID."""
    return 1 if any(node.is_changed for node in result.nodes) or result.new_guids else 0


def _shown(value: bytes) -> str:
    text = value[:SHOWN_BYTES].hex(" ")
    return text + (f" ... ({len(value)} bytes)" if len(value) > SHOWN_BYTES else f" ({len(value)} bytes)")


def format_report(result: SComparison, limit: int = 10) -> list[str]:
    """The report's lines: one per protected part, its differing leaves (at most ``limit``), then the GUIDs."""
    lines = []
    for node in result.nodes:
        name = f"{node.part.name} ({node.part.path})"
        if not node.is_changed:
            lines.append(f"unchanged  {name}" + ("" if node.in_before else " [absent in both]"))
            continue
        counts = f"{len(node.changed)} changed, {len(node.added)} added, {len(node.removed)} removed"
        lines.append(f"CHANGED    {name}: {counts}")
        if node.in_before != node.in_after:
            lines.append(f"  the node is {'only in the file after' if node.in_after else 'only in the file before'}")
        for path, was, now in node.changed[:limit]:
            lines.append(f"  changed {path}: {_shown(was)} -> {_shown(now)}")
        lines.extend(f"  added   {path}" for path in node.added[:limit])
        lines.extend(f"  removed {path}" for path in node.removed[:limit])
    if result.guid_range is not None:
        first, last = result.guid_range
        lines.append(
            f"GUIDs {first:,} to {last:,}: {len(result.new_guids)} new, {len(result.old_guids)} already in the file before"
        )
        lines.extend(f"  NEW {hit.guid} at {hit.path}" for hit in result.new_guids[:limit])
        lines.extend(f"  old {hit.guid} at {hit.path}" for hit in result.old_guids[:limit])
        lines.append(
            f"asset watcher GUIDs: {result.watcher_guids} - expected after a start of a modded game; "
            "cleared when the save of the next plain start writes it (not counted)"
        )
    changed = exit_code(result)
    lines.append("RESULT: " + ("a protected part changed or a GUID is new" if changed else "protected parts unchanged"))
    return lines
