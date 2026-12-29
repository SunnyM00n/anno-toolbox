"""The window's side of the Inspector's section "Visibility and input": what the "Takes clicks?" verdict reads of
the selection and the last frame, the lines the section shows, and a flag turned over for the preview.

``lines_of(window)`` gives the section's read-only lines for the selected widget (``inspectdata.SLine``);
``markers_of(window)`` the hidden and unreachable widgets the preview can outline. The rules are ``clickrules``.
docs/apps/ui-editor.md, "Visibility and input".
"""

from __future__ import annotations

from ..formats import phoenixfields
from ..infra.i18n import N_, tr
from ..uicore.framepick import SSelection
from ..uiengine import bindings, clickrules, designpick, elements, layout, playstate
from ..uiengine.inspectdata import SLine
from .clickview import SMarker

MARKER_UNITS = 48.0  # the side of a hidden widget's outline where it stores no size [I]
ANSWERS = {clickrules.YES: N_("ui.clicks_answer_yes"), clickrules.NO: N_("ui.clicks_answer_no"),
           clickrules.PART: N_("ui.clicks_answer_yes")}  # fmt: skip


def _own_above(element: elements.SElement) -> list[elements.SElement]:
    """The widgets above an element in its own file, nearest first (the file itself left out)."""
    found, above = [], element.parent
    while above is not None and above.kind != "template":
        found.append(above)
        above = above.parent
    return found


def found_of(window) -> clickrules.SFound | None:
    """What the verdict reads for the window's selection: the widgets above it through every entered file, and the
    last frame's records; None with nothing selected."""
    element = window.m_selected
    if element is None or element.kind == "template" or window.doc is None:
        return None
    above = _own_above(element)
    level, files = window.m_selection.level, window.game.m_files
    for depth in range(len(level) - 1, -1, -1):  # the containers that place the entered files, innermost first
        placed = designpick.resolve(
            files, window.doc.m_key, window.m_top, SSelection(level[:depth], level[: depth + 1])
        )
        holder = placed[2] if placed is not None else None
        if holder is not None:
            above += [holder, *_own_above(holder)]
    frame = window.m_frame
    records = {hit.trail: hit for hit in (frame.picks if frame is not None else ())}
    return clickrules.SFound(element, tuple(above), records.get(window.m_selection.path), records)


def lines_of(window, root: dict, describe) -> list[SLine]:
    """The section's lines for the selected widget: "Takes clicks?" and one for each flag that shows it (``root``:
    the file the selection stands in, ``describe`` names a binding's end)."""
    found = found_of(window)
    if found is None:
        return []
    verdict = clickrules.takes_clicks(found)
    text = f"{tr(ANSWERS[verdict.answer])}: {tr(verdict.why, **verdict.fields)}"
    lines = [SLine(tr("ui.takes_clicks"), text, verdict.mark, tr("ui.takes_clicks_tip"))]
    for flag in clickrules.flags_of(bindings.read(root), found.element.guid):
        lines.append(_flag_line(window, flag, describe(flag.end)))
    return lines


def _flag_line(window, flag: clickrules.SFlag, name: str) -> SLine:
    """One flag's line: when the widget shows, what the preview has for the flag now, and the toggle."""
    if flag.shown_when is None:
        text = tr("ui.flag_follows", target=flag.target, flag=name, operator=flag.operator)
    else:
        text = tr("ui.flag_shown_on", flag=name) if flag.shown_when else tr("ui.flag_shown_off", flag=name)
    samples = window.m_samples
    key = clickrules.flag_key(list(samples.m_seen), flag.end)
    label = tr("ui.shown_in_game_when")
    if key is None:
        return SLine(label, f"{text} {tr('ui.flag_no_sample')}", clickrules.FILE, tr("ui.flag_no_sample_tip"))
    now = bool(samples.m_values.get(key, samples.m_seen.get(key)))
    state = tr("ui.flag_now_on") if now else tr("ui.flag_now_off")
    return SLine(label, f"{text} {state}", clickrules.FILE, tr("ui.flag_toggle_tip", key=window._describe_key(key)),
                 tr("ui.flag_toggle"), lambda: window._sample_changed(key, not now))  # fmt: skip


def markers_of(window) -> list[SMarker]:
    """The widgets the preview outlines on demand: those of the open file whose box the layout left hidden, and the
    recorded ones no input reaches for a ``Scale`` of 0 or a ``HitArea`` of none (theirs or of something above)."""
    frame, top = window.m_frame, window.m_top
    if frame is None or top is None:
        return []
    found, seen = [], set()
    for element in top.walk():
        box = frame.boxes.get(id(element.node))  # pattern: ok (the frame keys its boxes so; the tree outlives it)
        path = designpick.own_path(element)
        if box is None or path is None or box.is_visible or getattr(box, "is_mask", False):
            continue
        size = box.size if min(box.size) > 0 else _stored_size(element)
        found.append(SMarker(path, element.name, box.matrix, size, tr("ui.marker_hidden")))
        seen.add(path)
    for hit in frame.picks:
        if hit.is_cut and hit.trail not in seen and all(step[0] for step in hit.trail):
            seen.add(hit.trail)
            kid = clickrules.kid_of(hit)
            why = tr("ui.marker_scale") if playstate.is_scale_zero(kid) else tr("ui.marker_no_input")
            size = (
                hit.size
                if min(layout.bounds(hit.matrix, *hit.size)[2:]) > 0 and _has_extent(hit)
                else (MARKER_UNITS, MARKER_UNITS)
            )
            found.append(SMarker(hit.trail, getattr(hit.element, "name", ""), _unscaled(hit.matrix), size, why))
    return found


def _stored_size(element: elements.SElement) -> tuple[float, float]:
    """A hidden widget's stored ``Size`` where it has one, else the marker's square [I]."""
    stored = phoenixfields.get(element.node, "Size")
    if isinstance(stored, (tuple, list)) and len(stored) >= 2 and min(stored[:2]) > 0:
        return (float(stored[0]), float(stored[1]))
    return (MARKER_UNITS, MARKER_UNITS)


def _has_extent(hit) -> bool:
    left, top, right, bottom = layout.bounds(hit.matrix, *hit.size)
    return right - left > 1e-6 and bottom - top > 1e-6


def _unscaled(matrix: tuple) -> tuple:
    """A record's matrix for its outline: as it is, unless a ``Scale`` of 0 squeezed an axis away - then only its
    place, so that the outline has a size to be seen and clicked [I]."""
    a, b, c, d, e, f = matrix
    return matrix if abs(a * d - b * c) > 1e-9 else (1.0, 0.0, 0.0, 1.0, e, f)
