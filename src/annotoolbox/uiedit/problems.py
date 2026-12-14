"""The UI editor's Problems dock (Qt): what the preview could not resolve in the open file (widget files and pictures
the game does not have, fonts that did not load, values that are placeholders) beside the layout checks' findings
(``checkdock``), with the count of both in the dock's title.

``show_notes(window)`` lists the first after a layout; ``retitle(window)`` counts. docs/ui-editor.md, "The window".
"""

from __future__ import annotations

from ..infra.i18n import tr


def notes(window) -> list[str]:
    """What the shown frame left open, one line each (none: every reference of the open file resolves)."""
    found = list(window.m_frame.notes) if window.m_frame is not None else []
    pictures = window.m_pictures
    found += [tr("ui.picture_not_game", name=name) for name in sorted(pictures.m_missing)] if pictures else []
    found += [tr("ui.picture_slot_no_icon", name=name) for name in sorted(pictures.m_standins)] if pictures else []
    found += window.m_fonts.notes() if window.m_frame is not None else []  # the game's fonts that did not load, and why
    made = sum(1 for key in window.m_samples.m_seen if key in window.m_samples.m_generated)
    if made:
        found.append(tr("ui.values_placeholders_sample_grey", n=made))
    return found


def show_notes(window) -> None:
    """The notes of the frame just shown, listed; the title counts them with the layout checks' findings."""
    found = notes(window)
    window.checks.clear()
    window.checks.addItems(found or [tr("ui.every_reference_open_file_resolves")])
    window.m_note_count = len(found)
    retitle(window)


def retitle(window) -> None:
    """Problems (n): the notes and the layout checks' findings together."""
    findings = [found for found in window.layout_checks.m_findings if found.check != "note"]
    count = getattr(window, "m_note_count", 0) + len(findings)
    window.docks["Problems"].setWindowTitle(tr("ui.title.problems_n", n=count))
    window.status_parts.set_problems(count)  # the status bar's count: a click shows the dock
