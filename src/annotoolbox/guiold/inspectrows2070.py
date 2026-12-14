"""What the old interface's Inspector says about three pieces of 2070's engine: an effect panel's tilt, a scroll
box's bars and a card layout's transition. Each row carries the evidence mark of what it states. No Qt.

``rows(node)`` gives (label, value) pairs for a placed widget, the value ending in its mark; empty for a widget that
is none of the three. The values are read through ``tilt2070``, ``scroll2070`` and ``cards2070``, the pieces that
draw them (docs/ui/old-gui-engine.md, "O2: scroll bars, card flips and the tilt").
"""

from __future__ import annotations

from ..infra.i18n import N_, tr
from ..sources.assetdb import decimal
from . import cards2070, placing, scroll2070, tilt2070
from .placing import SNode

FILE, PROGRAM, OURS = "[F]", "[E]", "[I]"  # docs/evidence.md
MODES = {scroll2070.NEVER: N_("ui.old_bar_never"), scroll2070.ALWAYS: N_("ui.old_bar_always"),
         scroll2070.WHEN_NEEDED: N_("ui.old_bar_when_needed")}  # fmt: skip
DEFAULT_DURATION_MS = 300.0  # what the played transition takes where the layout names none (``play2070``)


def transition_name(kind: int) -> str:
    """What a card layout's ``TRANSITIONTYPE`` does, in words (the types are the game's own [E])."""
    if kind in cards2070.FLIPS:
        return tr("ui.old_flip_vertical") if cards2070.FLIPS[kind] == "x" else tr("ui.old_flip_horizontal")
    if kind == cards2070.CROSS_FADE:
        return tr("ui.old_cross_fade")
    if kind in cards2070.KEPT:
        return tr("ui.old_both_shown")
    if kind in cards2070.SLIDES:
        way = {8: N_("ui.old_slide_down"), 9: N_("ui.old_slide_up"), 10: N_("ui.old_slide_right"),
               11: N_("ui.old_slide_left")}[kind]  # fmt: skip
        return tr(way)
    return tr("ui.old_at_once")


def _tilt(node: SNode) -> list[tuple[str, str]]:
    tilt = tilt2070.tilt_of(node) or tilt2070.STilt()
    window = tr("ui.old_vanishing_own") if not tilt.vanishing_window else str(tilt.vanishing_window)
    return [
        (
            "XROT, YROT, ZROT",
            f"{tilt.x_rot:g}, {tilt.y_rot:g}, {tilt.z_rot:g} rad {OURS}",
        ),  # i18n: ok (the files' names)
        ("XROTCENTER, YROTCENTER", f"{tilt.pivot[0]:g}, {tilt.pivot[1]:g} {OURS}"),  # i18n: ok
        ("ZVALUE", f"{tilt.depth:g} {FILE}"),  # i18n: ok
        ("VANISHINGPOINTWINDOW", f"{window} {OURS}"),  # i18n: ok
    ]


def _bars(node: SNode) -> list[tuple[str, str]]:
    found = []
    for bar in scroll2070.AXES:
        mode = scroll2070.bar_mode(node, bar)
        name = tr(MODES[mode]) if mode in MODES else str(mode)
        found.append((f"SCROLLBAR_{bar.upper()}", f"{mode}: {name} {FILE}"))
        named = decimal(node.props.get(f"SCROLLBAR_{bar.upper()}_STEP_SIZE"), 0.0) > 0
        step = f"{scroll2070.step_of(node, bar):g}"
        text = tr("ui.old_step_px", step=step) if named else tr("ui.old_step_default", step=step)
        found.append((f"SCROLLBAR_{bar.upper()}_STEP_SIZE", f"{text} {FILE}, px {OURS}"))
    return found


def _cards(node: SNode) -> list[tuple[str, str]]:
    kind = int(placing.prop(node, "TRANSITIONTYPE") or 0)
    duration = float(placing.prop(node, "TRANSITIONDURATION", f"{DEFAULT_DURATION_MS:g}") or 0)
    return [
        ("TRANSITIONTYPE", f"{kind}: {transition_name(kind)} {PROGRAM}"),  # i18n: ok
        ("TRANSITIONDURATION", f"{duration:g} ms {FILE}"),  # i18n: ok
    ]


def rows(node: SNode) -> list[tuple[str, object]]:
    """The rows of a placed widget for the Inspector, under one heading each: the tilt of an effect panel, the bars
    of a widget that can scroll, the transition of a card layout. The marks' meaning is the heading's last row."""
    found: list[tuple[str, object]] = []
    if node.kind == "EFFECTPANEL":
        found.append((tr("ui.old_tilt"), dict(_tilt(node))))
    if node.kind in scroll2070.SCROLLING:
        found.append((tr("ui.old_scroll_bars"), dict(_bars(node))))
    if node.kind == "CARDLAYOUT":
        found.append((tr("ui.old_card_transition"), dict(_cards(node))))
    if found:
        found.append((tr("ui.old_marks"), tr("ui.old_marks_text")))
    return found
