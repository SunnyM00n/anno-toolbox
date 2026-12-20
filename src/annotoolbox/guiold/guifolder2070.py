"""Write a dialog edit to a folder: the edited and new sources by their game path, ``poolgroups.xml`` with the new
frames, the edit file and a report of the checks. Nothing of the install is touched (docs/ui/old-gui-writer.md,
section 3.3).

``write_to_folder(edit, old, folder)`` is the entry; it checks the edit, composes the files, reads each back, and only
then writes anything, each file whole or not at all. The archive and the install are not part of it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from ..infra import buildcache
from .files import COldGui
from .gui2070 import parse_widget_file
from .guicheck2070 import CGuiIndex, SProblem
from .guiedit2070 import EDIT_FILE, SGuiEdit, render_edit
from .guiverify2070 import verify
from .guiwrite2070 import CGuiRefused, SComposed, compose

REPORT_FILE = "report.json"


@dataclass
class SFolderReport:
    """What was written: the game paths of the changed and the new files, and for each changed template how many
    widgets of the game use it (a changed shipped template changes all of them)."""

    folder: Path
    changed: list[str] = field(default_factory=list)
    created: list[str] = field(default_factory=list)
    template_users: dict[str, int] = field(default_factory=dict)


def template_users(old: COldGui, files: list[str]) -> dict[str, int]:
    """For each template file of ``files``: the widgets of the game's dialogs and templates that name it, directly or
    through another template's chain."""
    names = {parse_widget_file(old.read(file)).path_id: file for file in files}
    counts = dict.fromkeys(files, 0)
    if not names:
        return counts
    templates = old.templates()
    for path in old.dialogs():
        for widget in old.dialog(path).walk():
            for template in templates.chain(widget.templates):
                if template.path_id in names:
                    counts[names[template.path_id]] += 1
    return counts


def composed_files(edit: SGuiEdit, old: COldGui, index: CGuiIndex | None = None) -> SComposed:
    """The files an edit writes, each read back and held against the edit; ``CGuiRefused`` for a broken rule or a file
    that does not read back as the edit says."""
    composed = compose(edit, old, index)
    differing = verify(composed, edit, old)
    if differing:
        raise CGuiRefused([SProblem("read back", reason) for reason in differing])
    return composed


def write_to_folder(edit: SGuiEdit, old: COldGui, folder: Path, index: CGuiIndex | None = None) -> SFolderReport:
    """The edit's files into ``folder`` by game path, with the edit file and ``report.json``; ``CGuiRefused`` (and no
    file written) for a broken rule or a file that does not read back as the edit says."""
    composed = composed_files(edit, old, index)
    templates = [file for file in composed.changed if file.endswith(".tpl")]
    report = SFolderReport(
        folder, composed.changed, composed.created, template_users(old, templates) if templates else {}
    )
    root = folder.resolve()
    outside = [file for file in composed.files if not (root / file).resolve().is_relative_to(root)]
    if outside:
        raise CGuiRefused([SProblem("files", f"{file} would be written outside {folder}") for file in outside])
    for file, data in composed.files.items():
        buildcache.write_atomic(folder / file, data)
    buildcache.write_atomic(folder / EDIT_FILE, render_edit(edit).encode("utf-8"))
    summary = {
        "changed": report.changed,
        "created": report.created,
        "template_users": report.template_users,
        "checks": {"rules": "passed", "read_back": "passed"},
    }
    buildcache.write_atomic(folder / REPORT_FILE, (json.dumps(summary, indent=2) + "\n").encode("utf-8"))
    return report
