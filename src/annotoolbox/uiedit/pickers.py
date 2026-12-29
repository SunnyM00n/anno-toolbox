"""Choosing a reference instead of typing a GUID (Qt): a dialog that lists the game's and the project's UI files of
the kind a field takes - image assets for ``Image``, text styles for ``TextStyle``, widget files for a container's
``Template`` - by name, with a filter; and the drag of a palette entry into the preview.

``select(parent, files, kinds, title)`` asks for one; which kinds a field takes and the candidates are
``uiengine.inspectdata`` (``kind_of_field``, ``entries``).
docs/apps/ui-editor.md "Editing".
"""

from __future__ import annotations

from ..infra.i18n import tr
from ..suite.widgets.widgets import pick_from_list
from ..uiengine import inspectdata, uifiles


def pick(parent, files: uifiles.CUiFiles, kinds: tuple[str, ...], title: str) -> str | None:
    """Ask for a file of ``kinds`` among the game's and the project's, by name; its key, or None when cancelled."""

    def rows(text: str) -> list[tuple[str, object]]:
        return list(inspectdata.file_rows(files, kinds, text))

    return pick_from_list(parent, title, "", rows, size_px=(520, 600), placeholder=tr("ui.filter_name_guid"))
