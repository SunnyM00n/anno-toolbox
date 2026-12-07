"""Which tip the pointer asks for: the first enabled ``InfoTip`` front to back, a ``Blocker`` that hides it, the area a tip
hangs on (an area is not a source), the box a tip hangs on."""

from __future__ import annotations

from tests.uiengine.components.interactionfakes import hit

from annotoolbox.uiengine import playinput
from annotoolbox.uiengine.components import infotiparea as a

TIP_A, TIP_B, TIP_C, AREA, BLOCK = 2, 3, 4, 5, 6
RIGHT, LEFT, TOP_LEFT = 0x5C930D67, 0x59E5E38C, 0x5DCED2D4


def tip(name: str, uid: int, definition: int, **values) -> tuple:
    """A widget with an ``InfoTip`` component ``uid`` naming ``definition`` (the properties by their constants)."""
    held = {(uid, a.TIP_GUID): definition, **{(uid, getattr(a, key)): found for key, found in values.items()}}
    return hit(name, held), uid


def block(name: str, enabled: bool = True) -> tuple:
    return hit(name, {(BLOCK, playinput.BLOCKER_ENABLED): enabled}), BLOCK


def test_a_widget_with_an_enabled_info_tip_asks_for_its_own_tip_over_its_box():
    widget, uid = tip("Button", TIP_A, 77, TIP_REF=500, TIP_ALIGNMENT=LEFT, TIP_AREA_ALIGNMENT=RIGHT)
    asked, is_blocked = a.request([(widget, uid)], [], [], [widget])
    assert not is_blocked and (asked.definition, asked.ref) == (77, 500)
    assert asked.area == (0.0, 0.0, 100.0, 100.0)
    assert (asked.area_alignment, asked.tip_alignment) == ("Right", "Left")
    assert not asked.is_at_pointer


def test_a_tip_that_is_off_has_no_guid_or_is_not_under_the_pointer_asks_for_nothing():
    widget, uid = tip("Button", TIP_A, 77)
    off = hit("Off", {(TIP_B, a.TIP_GUID): 78, (TIP_B, a.TIP_ENABLED): False})
    nameless = tip("Nameless", TIP_C, 0)
    assert a.request([(widget, uid), (off, TIP_B)], [], [], [off]) == (None, False)
    assert a.request([(widget, uid)], [], [], []) == (None, False)
    assert a.request([nameless], [], [], [nameless[0]]) == (None, False)


def test_one_tip_shows_the_frontmost_widgets():
    low, low_uid = tip("Low", TIP_A, 1)
    high, high_uid = tip("High", TIP_B, 2)
    asked, _ = a.request([(low, low_uid), (high, high_uid)], [], [], [low, high])
    assert asked.definition == 2


def test_an_enabled_blocker_in_front_hides_the_tip_behind_it_and_a_tip_in_front_of_it_wins():
    behind, uid = tip("Behind", TIP_A, 1)
    blocker, blocker_uid = block("Blocker")
    assert a.request([(behind, uid)], [], [(blocker, blocker_uid)], [behind, blocker]) == (None, True)
    in_front, front_uid = tip("Front", TIP_B, 2)
    asked, is_blocked = a.request(
        [(behind, uid), (in_front, front_uid)], [], [(blocker, blocker_uid)], [blocker, in_front]
    )
    assert asked.definition == 2 and not is_blocked
    off, off_uid = block("Off", enabled=False)
    assert a.request([(behind, uid)], [], [(off, off_uid)], [behind, off])[0].definition == 1


def test_an_area_is_not_a_source_but_where_a_tip_with_its_id_hangs():
    tipped, tip_uid = tip("Tip", TIP_A, 10, TIP_ID=a.ID_ENTRIES[2])
    area = hit(
        "Area", {(AREA, a.IDS[2]): True, (AREA, a.AREA_ALIGNMENT): TOP_LEFT}, at=(300.0, 40.0), size=(50.0, 20.0)
    )
    assert a.request([], [(area, AREA)], [], [area]) == (None, False)  # hovering the area asks for nothing
    asked, _ = a.request([(tipped, tip_uid)], [(area, AREA)], [], [tipped])
    assert asked.area == (300.0, 40.0, 350.0, 60.0) and asked.area_alignment == "TopLeft"
    other = hit("Other", {(AREA, a.IDS[0]): True}, at=(300.0, 40.0), size=(50.0, 20.0))
    own, _ = a.request([(tipped, tip_uid)], [(other, AREA)], [], [tipped])
    assert own.area == (0.0, 0.0, 100.0, 100.0)  # no area has its flag on: the tip's own box
    off = hit("Off", {(AREA, a.ENABLED): False, (AREA, a.IDS[2]): True}, at=(300.0, 40.0), size=(50.0, 20.0))
    assert a.request([(tipped, tip_uid)], [(off, AREA)], [], [tipped])[0].area == (0.0, 0.0, 100.0, 100.0)


def test_the_area_offset_and_size_addition_move_and_grow_the_box():
    widget, uid = tip("Button", TIP_A, 7, TIP_AREA_OFFSET=(5.0, -5.0), TIP_AREA_ADDITION=(10.0, 20.0))
    asked, _ = a.request([(widget, uid)], [], [], [widget])
    assert asked.area == (5.0, -5.0, 115.0, 115.0)


def test_a_tip_that_follows_the_pointer_says_so():
    widget, uid = tip("Button", TIP_A, 7, TIP_AT_POINTER=True)
    assert a.request([(widget, uid)], [], [], [widget])[0].is_at_pointer


def test_the_box_of_a_turned_widget_is_its_bounds():
    turned = hit("Turned", size=(10.0, 20.0))
    assert a.box_of(turned) == (0.0, 0.0, 10.0, 20.0)
