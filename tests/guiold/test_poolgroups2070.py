"""``poolgroups.xml`` is the game's own file with the new frames appended and nothing else changed."""

import pytest
from tests.guiold.guiwritefakes import POOLS

from annotoolbox.guiold.gui2070 import CGuiFileError
from annotoolbox.guiold.poolgroups2070 import add_frames, read_pools


def test_the_groups_and_their_frames_are_read_in_order():
    assert read_pools(POOLS.encode()) == {"Default": ["TEST"], "Game": []}


def test_a_new_frame_goes_into_the_group_it_names_and_the_rest_stays_as_it_was():
    data = add_frames(POOLS.encode(), {"Game": ["NEW"], "Default": ["A", "B"]})
    assert read_pools(data) == {"Default": ["TEST", "A", "B"], "Game": ["NEW"]}
    default = "    <Frame>\r\n      <Name>TEST</Name>\r\n    </Frame>\r\n"
    assert default.encode() in data
    assert data.replace(b"    <Frame>\r\n      <Name>NEW</Name>\r\n    </Frame>\r\n", b"").count(b"NEW") == 0


def test_no_new_frame_gives_the_games_own_bytes():
    assert add_frames(POOLS.encode(), {}) == POOLS.encode()
    assert add_frames(POOLS.encode(), {"Game": []}) == POOLS.encode()


def test_a_group_the_file_lacks_is_refused():
    with pytest.raises(CGuiFileError, match="no pool group Nowhere"):
        add_frames(POOLS.encode(), {"Nowhere": ["X"]})


def test_a_group_without_a_name_is_a_file_error():
    with pytest.raises(CGuiFileError, match="without a Name"):
        read_pools(b"<PoolGroupList><PoolGroup/></PoolGroupList>")
    with pytest.raises(CGuiFileError):
        read_pools(b"<PoolGroupList>")
