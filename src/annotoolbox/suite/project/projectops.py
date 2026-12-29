"""What the Project window decides, without a window: the project its fields make, the notes of what each app holds, the
build and install as one piece of work, and the lines a finished job says.

``projectpanel.CProjectDialog`` reads the fields and shows what these return; a test runs them on plain values
(docs/tool-suite.md, C4). The project file and the build itself are ``suite.project.project``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ...infra.i18n import N_, number, tr
from . import guidranges, projectdeps
from . import project as projects

if TYPE_CHECKING:
    from .guidrangedialog import SSelection

_RANGE_WORDS = {
    guidranges.OWN: N_("common.my_own_range_lower"),
    guidranges.PUBLIC: N_("common.declared_free_range"),
    guidranges.CUSTOM: N_("common.typed_in"),
}


def ids(text: str) -> list[str]:
    """The mod ids typed into a dependency field (commas or semicolons between them)."""
    return [part.strip() for part in text.replace(";", ",").split(",") if part.strip()]


def range_text(selection: SSelection) -> str:
    """The GUID range as the window shows it: its span and how it was chosen."""
    first_guid, last_guid = selection.span
    return f"{number(first_guid)} - {number(last_guid)} ({tr(_RANGE_WORDS[selection.choice])})"


def handovers(parts: Iterable[projects.SPart]) -> dict:
    """The apps' ways to take an imported mod's carried files (``SPart.handover`` and its ``more``), by the part's key
    (the further ways: ``<key>+<n>``)."""
    out = {}
    for part in parts:
        handover: Any = part.handover  # a `suite.project.handovers.SHandover`, kept untyped in `SPart`
        if handover is not None:
            out[part.key] = handover
            out.update({f"{part.key}+{index}": more for index, more in enumerate(handover.more, 1)})
    return out


def contents_notes(parts: Iterable[projects.SPart], project: projects.CProject) -> list[str]:
    """One line per app: whether it holds edits to build for the project, nothing, or could not be read."""
    notes = []
    for part in parts:
        title = tr(part.title)
        try:
            has_edits = part.has_work(project)
        except (OSError, ValueError) as exc:
            notes.append(tr("common.part_not_read_error", part=title, error=exc))
            continue
        notes.append(
            tr("common.edits_to_build", part=title) if has_edits else tr("common.part_nothing_game", part=title)
        )
    return notes


@dataclass(frozen=True)
class SProjectFields:
    """What the Project window's fields say; ``dependencies`` is the field text by kind."""

    mod_id: str
    name: str
    version: str
    game: str
    selection: SSelection
    dependencies: dict[str, str]
    bundle: list[str]


def edited_project(base: projects.CProject, fields: SProjectFields, settings) -> tuple[projects.CProject, list[str]]:
    """The project the fields make, and the lines for GUID range problems that do not block. ``ValueError`` with the
    reason when they make no project."""
    selection = fields.selection
    made = projects.CProject(
        base.folder,
        mod_id=fields.mod_id.strip(),
        name=fields.name.strip(),
        version=fields.version.strip() or "0.1.0",
        game=fields.game,
        category=base.category,
        description=base.description,
        guid_range=selection.span,
        guid_choice=selection.choice,
        guid_source=selection.source,
        dependencies=projectdeps.clean({kind: ids(text) for kind, text in fields.dependencies.items()}),
        bundle=list(fields.bundle),
        defined=base.defined,
    )
    made.validate()
    problems = guidranges.check(made.game, made.guid_range, projects.other_ranges(settings, made.folder, made.game))
    if guidranges.blocking(problems):
        raise ValueError(guidranges.blocking(problems)[0].text)
    return made, [tr("common.guid_range_problem", problem=problem.text) for problem in problems]


def make_project(folder: Path, game: str, settings) -> None:
    """A project in an empty ``folder``: its own GUID range reserved and the file saved (``ValueError`` or ``OSError``
    when that cannot be); ``game`` empty keeps the default."""
    made = projects.CProject.open(folder)
    if game:
        made.game = game
    made.choose_range(guidranges.OWN, "", made.guid_range, settings)
    made.save()


def work_safely(work: Callable):
    """``work()``, or the exception it raised: a build failure is shown in the log, as the background run does."""
    try:
        return work()
    except Exception as exc:  # pattern: ok (a build failure is shown in the log, as the background run does)
        return exc


def build_work(
    project: projects.CProject, parts, settings, deliveries, lines: list[str], should_then_install: bool
) -> Callable:
    """The build, and after it the install when asked, as one piece of work for a background run; its lines go into
    ``lines``."""

    def work():
        result = projects.build(project, parts, settings, lines.append, deliveries)
        if should_then_install:
            lines.append(projects.install_built(project, settings, deliveries, lines.append))
        return result

    return work


def built_lines(result, lines: list[str]) -> list[str]:
    """What a finished build says: its own lines, then the failure or the result's report."""
    out = list(lines)
    if isinstance(result, Exception):
        return [*out, tr("common.build_failed_error", error=f"{type(result).__name__}: {result}")]
    return [*out, *result.lines()]


def reapplied_lines(result) -> list[str]:
    """What a finished re-import says: the failure, or the lines of what it took."""
    return [tr("common.import_failed", error=result)] if isinstance(result, Exception) else list(result)
