"""2070's record sets (``formats.rsd2070``): the objects read, and what empty, foreign and cut input gives."""

import struct

import pytest
from tests.formats.formatfakes import cdata

from annotoolbox.formats import rsd2070


def _position(*values: float) -> bytes:
    return b"<Position>" + cdata(struct.pack(f"<{len(values)}q", *(round(v * 4096) for v in values))) + b"</Position>"


RECORD = (
    b"<VillageCenter>" + cdata(struct.pack("<2q", 3 * 4096, 4 * 4096)) + b"</VillageCenter>"
    b"<RecordSet><i><Name>first</Name><IsMainNode>1</IsMainNode><DependencyList><i>a</i><i></i></DependencyList>"
    b"<Rect><left>1</left><top>2</top><right>3</right><bottom>4</bottom></Rect><BuildList>"
    b"<i><Type>0</Type><GUID>10</GUID>" + _position(5, 6, 0) + b"<Direction>368640</Direction><m_bSetOnWater>1</m_bSetOnWater></i>"
    b"<i><Type>1</Type><GUID>11</GUID><Positions><i><x>1</x><y>2</y></i></Positions></i>"
    b"<i><Type>2</Type><MultiObject><i><GUID>12</GUID>" + _position(7, 8, 0) + b"<Variation>2</Variation></i></MultiObject></i>"
    b"</BuildList></i></RecordSet>"
)  # fmt: skip


def test_a_record_set_has_its_anchor_nodes_and_objects():
    record = rsd2070.read(RECORD)
    assert record.anchor == (3.0, 4.0) and len(record.nodes) == 1
    node = record.nodes[0]
    assert (node.name, node.is_main, node.after, node.rect) == ("first", True, ("a",), (1, 2, 3, 4))
    building, street, multi = node.objects
    assert (building.guid, building.x, building.z, building.angle, building.is_on_water) == (10, 5.0, 6.0, 90.0, True)
    assert (street.kind, street.tiles) == (rsd2070.STREET, ((1, 2),))
    assert multi.kind == rsd2070.MULTI and multi.parts == ((12, 7.0, 8.0, 0.0, 2),)


@pytest.mark.parametrize(
    "data", [b"", b"RDA not a record set", b"\x00\xff\x00\xff" * 16, b"<Other></Other>"],
    ids=["empty", "foreign magic", "binary", "other tree"],
)  # fmt: skip
def test_input_that_is_no_record_set_gives_an_empty_one(data):
    record = rsd2070.read(data)
    assert record.anchor == (0.0, 0.0) and record.nodes == []


def test_a_short_binary_point_reads_as_the_origin():
    data = b"<VillageCenter>" + cdata(b"\x01" * 5) + b"</VillageCenter>"
    assert rsd2070.read(data).anchor == (0.0, 0.0)


def test_a_file_cut_short_anywhere_reads_or_raises_value_error():
    for length in range(len(RECORD)):
        try:
            rsd2070.read(RECORD[:length])
        except ValueError:
            pass  # the tag tree's own error


def test_a_cut_binary_header_is_refused():
    with pytest.raises(ValueError):
        rsd2070.read(b"<VillageCenter>CDATA[\x01")


def test_a_number_that_is_none_raises_value_error():
    with pytest.raises(ValueError):
        rsd2070.read(b"<RecordSet><i><BuildList><i><Type>street</Type></i></BuildList></i></RecordSet>")
