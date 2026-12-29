"""The old interface's Inspector rows for the tilt, the scroll bars and the card transition
(``guiold.inspectrows2070``): what each row reads and the evidence mark it shows."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.guiold import inspectrows2070
from annotoolbox.guiold.inspectrows2070 import FILE, OURS, RULE
from annotoolbox.infra.i18n import tr


def _node(kind: str, **props) -> SimpleNamespace:
    return SimpleNamespace(kind=kind, props={name: str(value) for name, value in props.items()})


def _groups(node) -> dict:
    return dict(inspectrows2070.rows(node))


def test_an_effect_panels_tilt_is_shown_with_what_is_read_and_what_is_our_reading():
    panel = _node("EFFECTPANEL", XROT=0.5, YROT=-1.57, ZROT=0, XROTCENTER=580, YROTCENTER=0, ZVALUE=120,
                  VANISHINGPOINTWINDOW=4711)  # fmt: skip
    tilt = _groups(panel)["Tilt (effect panel)"]
    assert tilt["XROT, YROT, ZROT"] == f"0.5, -1.57, 0 rad {OURS}"  # that the angles are radians is our reading
    assert tilt["XROTCENTER, YROTCENTER"] == f"580, 0 {OURS}" and tilt["ZVALUE"] == f"120 {FILE}"
    assert tilt["VANISHINGPOINTWINDOW"] == f"4711 {OURS}"
    flat = _groups(_node("EFFECTPANEL"))["Tilt (effect panel)"]  # a panel left flat still says so
    assert flat["XROT, YROT, ZROT"].startswith("0, 0, 0") and flat["VANISHINGPOINTWINDOW"].startswith(
        "0: the panel itself"
    )
    assert "Marks" in _groups(panel) and all(mark in _groups(panel)["Marks"] for mark in (FILE, RULE, OURS))


def test_a_scroll_boxs_bars_show_their_mode_and_step_and_the_default_where_none_is_named():
    box = _node("SCROLLBOX", SCROLLBAR_VERT=2, SCROLLBAR_VERT_STEP_SIZE=40)
    bars = _groups(box)["Scroll bars"]
    assert bars["SCROLLBAR_VERT"] == f"2: when needed {FILE}" and bars["SCROLLBAR_HORZ"] == f"0: never {FILE}"
    assert (
        bars["SCROLLBAR_VERT_STEP_SIZE"] == f"{tr('ui.old_step_px', step=40)} {FILE}, px {OURS}"
    )  # that it counts pixels is ours
    assert bars["SCROLLBAR_HORZ_STEP_SIZE"].startswith(tr("ui.old_step_default", step=100).split(" (")[0])
    odd = _groups(_node("BOXLAYOUT", SCROLLBAR_VERT=7))["Scroll bars"]
    assert odd["SCROLLBAR_VERT"] == f"7: 7 {FILE}"  # a mode the files do not explain: shown as it is


def test_a_card_layouts_transition_is_named_by_its_type():
    cards = _groups(_node("CARDLAYOUT", TRANSITIONTYPE=1, TRANSITIONDURATION=450))["Card transition"]
    assert cards["TRANSITIONTYPE"] == f"1: flips about the vertical axis {RULE}"
    assert cards["TRANSITIONDURATION"] == f"450 ms {FILE}"
    names = {kind: inspectrows2070.transition_name(kind) for kind in (0, 2, 3, 5, 8, 9, 10, 11, 99)}
    assert names[0] == names[99] == "switches at once" and names[2] == "flips about the horizontal axis"
    assert (
        names[3] == "cross-fades" and names[5].startswith("shows both") and len({names[k] for k in (8, 9, 10, 11)}) == 4
    )
    plain = _groups(_node("CARDLAYOUT"))["Card transition"]
    assert plain["TRANSITIONTYPE"].startswith("0: switches at once") and plain["TRANSITIONDURATION"].startswith(
        "300 ms"
    )


def test_another_widget_has_none_of_these_rows():
    assert inspectrows2070.rows(_node("BUTTON", XROT=1)) == []
