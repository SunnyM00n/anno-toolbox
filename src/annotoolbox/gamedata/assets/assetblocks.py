"""The assets of one template in a game's asset XML text, found without parsing the file: for the readers that need a few fields of
a few assets out of files of many megabytes (``blocks``, ``field``). A reader that needs the whole tree uses ``xmltree``."""

from __future__ import annotations

import re
from collections.abc import Iterator


def blocks(text: str, template: str) -> Iterator[str]:
    """The assets of ``template``, each from its template line to its closing ``</Asset>`` (the rest of the text for an
    asset that has none)."""
    marker = f"<Template>{template}</Template>"
    start = text.find(marker)
    while start >= 0:
        end = text.find("</Asset>", start)
        yield text[start:] if end < 0 else text[start:end]
        if end < 0:
            return
        start = text.find(marker, end)


def field(block: str, name: str) -> str:
    """The text of ``<name>`` in a block, trimmed; empty where there is none."""
    match = re.search(rf"<{name}>([^<]*)</{name}>", block)
    return match.group(1).strip() if match else ""


def blocks_matching(text: str, pattern: str) -> Iterator[tuple[str, str]]:
    """``(template, block)`` of each asset whose template matches the regular expression ``pattern``; the block runs
    from after its template line to its closing ``</Asset>`` (an asset that has none is not yielded)."""
    marker = re.compile(rf"<Asset>\s*<Template>({pattern})</Template>")
    for match in marker.finditer(text):
        end = text.find("</Asset>", match.end())
        if end < 0:
            return
        yield match.group(1), text[match.end() : end]
