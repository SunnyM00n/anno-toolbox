"""The assets of an open document as rows for "Go to…", without Qt: one (text, GUID) pair per asset.

``go_to_rows(doc, query)`` is what the Assets window hands ``windowkit.go_to_action``: the document's assets (the new
ones of the change set first, the removed ones left out) whose name, GUID or template holds every word typed.
"""

from __future__ import annotations

from collections.abc import Iterator

from ..gamedata.assets.assetdoc import CAssetDocument
from ..suite.shell import gotorows


def _assets(doc: CAssetDocument) -> Iterator[tuple[str, object]]:
    removed = set(doc.m_changes.m_removed)
    guids = [*doc.m_changes.m_new, *(entry.guid for entry in doc.m_index.m_entries if entry.guid not in removed)]
    for guid in guids:
        name = doc.name(guid)
        yield f"{name}  {guid}  {doc.template(guid)}".strip(), guid


def go_to_rows(doc: CAssetDocument | None, query: str) -> list[tuple[str, object]]:
    """The (text, GUID) pairs of ``doc``'s assets that match ``query``; none without a document."""
    return [] if doc is None else gotorows.by_words(_assets(doc), query)
