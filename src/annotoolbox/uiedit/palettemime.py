"""A palette entry dragged into the preview (Qt): the mime data it carries, "what|which".

Neutral on purpose: the preview reads it without knowing which engine's files the entry names (``pickers`` lists those
files). docs/apps/ui-editor.md "Editing".
"""

from __future__ import annotations

from PySide6.QtCore import QMimeData

MIME = "application/x-ui-palette"


def palette_mime(what: str, which: str) -> QMimeData:
    data = QMimeData()
    data.setData(MIME, f"{what}|{which}".encode())
    return data


def read_mime(data: QMimeData) -> tuple[str, str] | None:
    if not data.hasFormat(MIME):
        return None
    what, _, which = bytes(data.data(MIME).data()).decode().partition("|")
    return what, which
