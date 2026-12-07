"""A feedback file read for playing (``models.feedbackread``): dummies, groups, splines and actors of a synthetic
2070 file, and what damaged input gives."""

import random
import struct

import pytest
from tests.formats.formatfakes import cdata
from tests.models.feedbackfakes import DUMMIES, PLAY, WALK, dummy, fc2070, fixed_bytes, item

from annotoolbox.formats import isd2070
from annotoolbox.models import feedbackread


def read(data: bytes) -> feedbackread.SFeedback:
    return feedbackread.read(isd2070.parse(data))


def test_dummies_are_read_in_metres_with_their_heading():
    found = read(fc2070(b"", DUMMIES))
    first = found.dummies["Fisher_0"]
    assert first.position == (1.0, 0.5, 2.0)  # the file stores x, z, height
    assert first.heading == pytest.approx(2 * 0.5236, abs=1e-3)  # a turn of 60 degrees about +y
    assert found.dummies["Fisher_1"].position == (3.0, 0.0, 4.0)
    assert found.dummy("Fisher_1") is found.dummies["Fisher_1"] and found.dummy("none") is None


def test_the_newer_games_floats_and_a_dummy_id_are_read():
    data = (
        b"<DummyRoot><Dummies><i><Name>a</Name><Id>7</Id><Position><x>1</x><y>2</y><z>3</z></Position>"
        b"<Orientation><y>1</y><w>0</w></Orientation><HeightAdaptationMode>3</HeightAdaptationMode></i>"
        b"<i><Name>no position</Name></i></Dummies></DummyRoot>"
    )
    found = read(data)
    assert list(found.dummies) == ["a"]
    assert found.dummy(ident=7).position == (1.0, 2.0, 3.0) and found.dummy(ident=7).height_mode == 3


def test_a_dummy_stands_over_the_ground_by_its_height_mode():
    stood = feedbackread.SDummy("d", 0, (1.0, -2.0, 3.0), 0.0, feedbackread.KEEP_ON_GROUND)
    assert stood.placed(ground=1.0, origin=5.0) == (1.0, 3.0, 3.0)  # kept above the ground
    assert feedbackread.SDummy("d", 0, (0.0, 1.0, 0.0), 0.0, 1).placed(ground=4.0) == (0.0, 5.0, 0.0)
    assert feedbackread.SDummy("d", 0, (0.0, 1.0, 0.0), 0.0, 0).placed(ground=4.0, origin=2.0) == (0.0, 3.0, 0.0)


def test_groups_name_their_dummies_and_an_element_draws_one():
    data = (
        b"<DummyRoot><Name>root</Name><Dummies></Dummies><Groups><i><Name>fishers</Name><Dummies>"
        + dummy("g0", 1.0, 1.0, 0.0)
        + dummy("g1", 2.0, 2.0, 0.0)
        + b"</Dummies></i></Groups></DummyRoot>"
    )
    found = read(data)
    assert [d.name for d in found.groups["fishers"]] == ["g0", "g1"] and list(found.group_paths) == [(0,)]
    node = isd2070.SNode("DummyGroup", data=struct.pack("<ii", 1, 0))
    assert found.group_dummy(node, random.Random(1)).name in ("g0", "g1")
    for words in ((0,), (-1, 0), (5, 0), (1, 9)):
        assert found.group_dummy(isd2070.SNode("g", data=struct.pack(f"<{len(words)}i", *words)), random) is None
    assert (
        found.group_dummy(None, random) is None and found.group_dummy(isd2070.SNode("g", data=b"123"), random) is None
    )


def _spline(name: str, approximation: bytes, control: bytes) -> bytes:
    return (
        b"<v><Name>" + name.encode() + b"</Name><Id>4</Id><ApproximationPoints>"
        + approximation
        + b"</ApproximationPoints><ControlPoints>"
        + control
        + b"</ControlPoints></v>"
    )  # fmt: skip


def test_a_spline_takes_the_control_points_where_it_has_too_few_approximation_points():
    def point(x: float) -> bytes:
        return b"<i>" + fixed_bytes(x, 0.0, 0.0) + b"</i>"

    splines = _spline("a", point(1) + point(2), point(3)) + _spline("b", point(1), point(3) + point(4))
    splines += _spline("empty", b"", b"")
    found = read(fc2070(b"", splines=splines))
    assert [p[0] for p in found.splines["a"].points] == [1.0, 2.0]
    assert [p[0] for p in found.splines["b"].points] == [3.0, 4.0]
    assert "empty" not in found.splines and found.splines["a"].id == 4


def test_an_actor_has_its_unit_states_loops_and_counts():
    items = item(guid=30022, states=(1, 2), elements=WALK + PLAY, count=3, extra="<CreateChance>40</CreateChance>")
    (actor,) = read(fc2070(items)).actors
    assert actor.units == ((30022, -1),) and actor.actor_count == actor.max_count == 3
    assert actor.chance == 40 and not actor.is_main_object and actor.should_scale_speed
    assert sorted(actor.states) == [1, 2]
    loop = actor.states[1][0]
    assert loop.dummy == "Fisher_0" and loop.sequence == 2000 and loop.is_visible
    assert [feedbackread.element_kind(e) for e in loop.elements] == [0, 1]


def test_barriers_are_counted_through_branches():
    barrier = "<i><elementType>7</elementType><BarrierId>5</BarrierId></i>"
    branch = f"<i><elementType>3</elementType><BranchList><i><pair2><Elements>{barrier}</Elements></pair2></i></BranchList></i>"
    out = feedbackread.Counter()
    feedbackread.barriers_in(isd2070.parse((barrier + branch).encode()).children, out)
    assert out == {5: 2}


def test_a_state_index_out_of_range_is_left_out():
    broken = item(states=(1,)).replace(b"<v>0</v>", b"<v>9</v>")
    assert read(fc2070(broken)).actors[0].states == {}


@pytest.mark.parametrize(
    "data", [b"", b"not a feedback file", b"\x00\x01\x02\xff" * 8, b"<Other><x>1</x></Other>"],
    ids=["empty", "text", "binary", "other tree"],
)  # fmt: skip
def test_input_that_is_no_feedback_file_gives_an_empty_record(data):
    assert read(data) == feedbackread.SFeedback()


def test_a_file_cut_short_anywhere_reads_or_raises_value_error():
    whole = fc2070(item(elements=WALK + PLAY), DUMMIES, _spline("a", b"<i>" + cdata(b"\x00" * 24) + b"</i>", b""))
    for length in range(0, len(whole), 7):
        try:
            read(whole[:length])
        except ValueError:
            pass  # the tree's own error


def test_short_binary_values_are_left_out():
    short = (
        b"<DummyRoot><Dummies><i><Name>a</Name><Position>"
        + cdata(b"\x01" * 8)
        + b"</Position></i></Dummies></DummyRoot>"
    )
    assert read(short).dummies == {}
    assert read(fc2070(b"<i><AssetVariationList><GuidVariationList>" + cdata(b"\x01") + b"</GuidVariationList>"
                       b"</AssetVariationList></i>")).actors[0].units == ()  # fmt: skip
