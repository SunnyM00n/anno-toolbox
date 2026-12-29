"""Where the asset patterns are stored and the error their readers raise.

The pattern files of each game live under ``gamedata/data/patterns/<game>/``: ``kinds/`` holds one file per kind of asset
and ``systems/`` one per game system. ``kinds_dir`` and ``systems_dir`` name those folders; ``CPatternError`` is what a
missing, unreadable or malformed pattern, system file or install raises (docs/reference/asset-patterns.md).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from ...sources import toolone

DATA_DIR = Path(__file__).parents[1] / "data" / "patterns"


class CPatternError(ValueError):
    """A pattern or system file is missing, unreadable or malformed, or an install holds no asset list."""


def kinds_dir(game: str) -> Path:
    """The folder of ``game``'s kind files (``117``, ``2070``, ``1800`` or ``2205``)."""
    return DATA_DIR / game / "kinds"


def systems_dir(game: str) -> Path:
    """The folder of ``game``'s system files."""
    return DATA_DIR / game / "systems"


def datasets_path(game: str) -> Path:
    """The file of ``game``'s datasets (the enums' members), where the game has them."""
    return DATA_DIR / game / "datasets.json"


def parse_file(tree, rel: str) -> ET.Element:
    """The root of the XML file ``rel`` of the install; an unreadable or damaged file raises ``CPatternError``."""
    try:
        return ET.fromstring(tree.read_text(rel))
    except (ET.ParseError, OSError) as error:
        raise CPatternError(f"{rel} is not readable: {error}") from error


def read_templates(tree, files) -> dict[str, list[str]]:
    """Template name -> its sorted property names over the template ``files`` the install holds (a later file's
    template replaces an earlier one's)."""
    blocks: dict[str, list[str]] = {}
    for rel in files:
        if tree.exists(rel):
            for template in toolone.iter_templates(parse_file(tree, rel), rel):
                blocks[template.name] = sorted(template.properties)
    return blocks
