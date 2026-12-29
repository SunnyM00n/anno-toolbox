"""The asset files 2205 loads: its group files' include lists followed from the root group file.

``included_files(tree)`` walks ``assets.xml`` and every group file it names (a ``Group`` holds the ``FileName`` of a file
that may itself hold groups) and returns the files in the order the game reads them; ``unlisted_files(tree)`` names the
asset files of the install that no include list reaches, which ``gamedata.patterns.game2205.pattern2205.asset_files`` reads all the same
(docs/asset-patterns-2205.md, "What is read").
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from .. import patterndata

ROOT_GROUP = "data/config/game/asset/assets.xml"
MAX_FILES = 10_000  # [I] a bound on the walk; a loop of group files ends at the second visit, this ends a runaway list


def _normal(name: str) -> str:
    return name.strip().replace("\\", "/").lower()


def _names(tree, rel: str) -> list[str]:
    """The ``FileName`` of every ``Group`` of the group file ``rel``, nested groups included, in document order."""
    try:
        root = ET.fromstring(tree.read_text(rel))
    except (ET.ParseError, OSError, KeyError) as error:
        raise patterndata.CPatternError(f"{rel} is not readable: {error}") from error
    return [
        _normal(name)
        for groups in root.findall("Groups")
        for group in groups.iter("Group")
        if (name := group.findtext("FileName")) and name.strip()
    ]


def included_files(tree) -> list[str]:
    """Every file the group files include, depth first from the root group file; a file the tree does not hold is
    left out, and a file named twice is listed once."""
    found: list[str] = []
    seen = {ROOT_GROUP}
    pending = [ROOT_GROUP]
    while pending and len(seen) < MAX_FILES:
        rel = pending.pop(0)
        if not tree.exists(rel):
            continue
        for name in _names(tree, rel):
            if name not in seen:
                seen.add(name)
                if tree.exists(name):
                    found.append(name)
                    pending.append(name)
    return found


def unlisted_files(tree, files: list[str]) -> list[str]:
    """The files of ``files`` (the install's asset files) that no include list names; the root group file is not one."""
    listed = set(included_files(tree)) | {ROOT_GROUP}
    return [rel for rel in files if rel not in listed]
