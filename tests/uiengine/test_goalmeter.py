"""The goal meter and "Replace with our own" without Qt: the count by kind, what a container asks of the file it places, which
files of ours fit, and the swap that keeps the values that still fit."""

from __future__ import annotations

import uuid

from tests.uiedit import uieditfakes as fakes

from annotoolbox.formats import phoenixedit, phoenixread
from annotoolbox.infra.i18n import tr
from annotoolbox.uiengine import elements, goalmeter

OURS = str(uuid.uuid5(uuid.NAMESPACE_URL, "ours"))


def _root(data: bytes) -> dict:
    return phoenixread.load(data, fakes.SCHEMA).m_root


def _ours(*properties: tuple[str, str]) -> dict:
    """A widget file of ours with the given custom properties (name, kind), uids as the fakes give them."""
    root = fakes.root_node(OURS)
    wf = phoenixedit.CWidgetFile(fakes.SCHEMA, root, versions=fakes.UIEDIT_VERSIONS)
    wf.add_instance(fakes.image_node("Picture"))
    for name, kind in properties:
        wf.add_property(name, kind)
    wf.finish("ours")
    return _root(fakes.ui_file_bytes("WI", root))


def _first() -> tuple[dict, elements.SElement]:
    outer = _root(fakes.outer_file())
    top = elements.tree(outer)
    return outer, goalmeter.instances_of(top, fakes.INNER)[0]


def test_the_meter_counts_each_file_once_by_kind_and_says_what_it_leaves_out():
    meter = goalmeter.SMeter(
        [
            goalmeter.SReach("widget", "a", "x"),
            goalmeter.SReach("widget", "a", "y"),
            goalmeter.SReach("font", "f", "x"),
        ]
    )
    assert meter.by_kind() == {"font": 1, "widget": 1} and meter.total() == 2
    assert (
        not meter.by_name_counted
        and meter.is_replaceable(meter.reached[0])
        and not meter.is_replaceable(meter.reached[2])
    )


def test_the_containers_that_place_a_file_are_found_and_what_the_file_asks_of_it_is_read():
    outer, first = _first()
    assert [each.name for each in goalmeter.instances_of(elements.tree(outer), fakes.INNER)] == ["First", "Second"]
    mine, inside, given = goalmeter.uses_on(outer, first)
    assert mine == {phoenixedit.unique_id(0x10000000, "Width")} and inside == set()
    assert given == {phoenixedit.unique_id(0x10000000, "Offset")}


def test_a_file_with_the_properties_the_container_uses_fits_and_one_that_lacks_or_retypes_one_does_not():
    outer, first = _first()
    theirs = _root(fakes.inner_file())
    assert goalmeter.compatibility(outer, first, theirs, _ours(("Offset", "vec3"), ("Width", "float"))) == []
    missing = goalmeter.compatibility(outer, first, theirs, _ours(("Offset", "vec3")))
    assert missing == [tr("ui.replace_missing_property", uid=f"{phoenixedit.unique_id(0x10000000, 'Width'):08x}")]
    retyped = goalmeter.compatibility(outer, first, theirs, _ours(("Offset", "float"), ("Width", "float")))
    assert retyped == [tr("ui.replace_type_differs", uid=f"{phoenixedit.unique_id(0x10000000, 'Offset'):08x}")]


def test_the_candidates_that_fit_come_first_and_each_carries_its_reasons():
    outer, first = _first()
    theirs = _root(fakes.inner_file())
    options = [
        ("b", "Poor", "file", _ours(("Offset", "vec3"))),
        ("a", "Good", "item", _ours(("Offset", "vec3"), ("Width", "float"))),
    ]
    found = goalmeter.candidates(outer, [first], theirs, options)
    assert [(each.title, each.fits) for each in found] == [("Good", True), ("Poor", False)]
    assert len(found[1].problems) == 1


def test_merged_meters_count_each_file_and_name_once_and_say_by_name_only_when_all_counted():
    a = goalmeter.SMeter([goalmeter.SReach("widget", "w", "x"), goalmeter.SReach("font", "f", "x")], [], True)
    b = goalmeter.SMeter([goalmeter.SReach("widget", "w", "x"), goalmeter.SReach("widget", "w", "y")], [], False)
    both = goalmeter.merged([a, b])
    assert len(both.reached) == 3 and both.by_kind() == {"font": 1, "widget": 1} and not both.by_name_counted
    assert goalmeter.merged([a, a]).by_name_counted
