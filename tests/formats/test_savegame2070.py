"""The packed parts of 2070's savegames: what ``savegame2070.unpack`` refuses with the module's own error."""

import struct
import zlib

import pytest

from annotoolbox.formats import savegame2070 as sg


def test_a_part_packs_and_unpacks():
    assert sg.unpack(sg.pack(b"tree" * 100)) == b"tree" * 100


def test_a_part_that_inflates_to_more_than_its_header_says_is_refused_without_building_it():
    bomb = sg.PACKED + struct.pack("<I", 10) + zlib.compress(bytes(5_000_000), 9)
    with pytest.raises(sg.CSave2070Error, match="more than the 10 bytes"):
        sg.unpack(bomb, "save.sww")


def test_a_part_that_inflates_to_less_or_is_no_zlib_stream_is_the_savegame_error():
    with pytest.raises(sg.CSave2070Error, match="the header says 9"):
        sg.unpack(sg.PACKED + struct.pack("<I", 9) + zlib.compress(b"abc"))
    with pytest.raises(sg.CSave2070Error, match="corrupt"):
        sg.unpack(sg.PACKED + struct.pack("<I", 9) + b"not zlib")
