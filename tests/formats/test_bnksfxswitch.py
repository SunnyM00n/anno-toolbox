"""bnksfxswitch: the sound-effect Switch container read whole and written from nothing."""

import struct

import pytest
from tests.soundedit.soundeditfakes import installed_banks

from annotoolbox.formats import bnk, bnkgraph, bnksfx, bnksfxswitch

GROUP, DEFAULT = 947342512, 7


def made(branches=None, **kwargs) -> bnk.SHircObject:
    branches = {7: [101], 8: [102], 9: [101]} if branches is None else branches
    return bnksfxswitch.sfx_switch(bnksfx.SDonors.own(), 55, 3, GROUP, DEFAULT, branches, **kwargs)


def test_a_made_switch_is_read_back_by_the_graph_reader_and_ours():
    object_ = made()
    graph = bnkgraph.read_graph([object_], 172)
    node = graph[55]
    assert node.is_exact and node.children == [101, 102] and node.parent == 3
    assert node.switch is not None and node.switch.group == GROUP and not node.switch.is_state_group
    assert node.switch.default == DEFAULT and node.switch.branches == {7: [101], 8: [102], 9: [101]}
    read = bnksfxswitch.read_sfx_switch(object_)
    assert read.children == [101, 102] and read.settings == [(101, 0, 0, 0), (102, 0, 0, 0)]
    assert bnksfxswitch.render_sfx_switch(read, 55).payload == object_.payload


def test_a_state_group_and_the_play_settings_survive_a_round_trip():
    read = bnksfxswitch.read_sfx_switch(made(is_state_group=True))
    assert read.is_state_group
    read.settings[1] = (102, 3, 250, 100)
    read.settings.append((777, 2, 0, 0))  # shipped containers list settings of nodes that are no child too
    again = bnksfxswitch.read_sfx_switch(bnksfxswitch.render_sfx_switch(read, 55))
    assert again.settings == [(101, 0, 0, 0), (102, 3, 250, 100), (777, 2, 0, 0)]


def test_the_children_are_the_branches_nodes_once_in_first_use_order():
    assert bnksfxswitch.read_sfx_switch(made({1: [30, 20], 2: [20, 10], 3: []})).children == [30, 20, 10]


def test_a_row_naming_a_node_that_is_not_a_child_is_refused():
    read = bnksfxswitch.read_sfx_switch(made())
    read.branches[7] = [999]
    with pytest.raises(ValueError, match="not its children"):
        bnksfxswitch.render_sfx_switch(read, 55)


def test_another_object_a_cut_payload_and_a_stray_tail_are_refused():
    object_ = made()
    with pytest.raises(ValueError, match="no Switch container"):
        bnksfxswitch.read_sfx_switch(bnk.SHircObject(bnkgraph.MIXER, 55, object_.payload))
    with pytest.raises(ValueError):
        bnksfxswitch.read_sfx_switch(bnk.SHircObject(bnkgraph.SWITCH, 55, object_.payload[:-5]))
    with pytest.raises(ValueError, match="does not end"):
        bnksfxswitch.read_sfx_switch(bnk.SHircObject(bnkgraph.SWITCH, 55, object_.payload + b"\0"))


def test_a_node_base_that_is_not_read_is_refused_with_its_own_error():
    cut = bnk.SHircObject(bnkgraph.SWITCH, 55, made().payload[:12])
    with pytest.raises(bnksfxswitch.CNodeBaseUnread, match="node base is not read"):
        bnksfxswitch.read_sfx_switch(cut)
    assert issubclass(bnksfxswitch.CNodeBaseUnread, ValueError)


def test_the_bytes_after_the_value_table_are_a_count_and_thirteen_bytes_a_child():
    payload = made().payload
    tail = payload[-(4 + 13 * 2) :]
    assert struct.unpack_from("<I", tail)[0] == 2 and tail[4:8] == struct.pack("<I", 101) and tail[8:17] == bytes(9)


def test_every_switch_container_of_117s_banks_renders_back_to_its_bytes():
    count = unread = 0
    for _path, data in installed_banks("anno117"):
        bank = bnk.parse(data)
        for object_ in bank.objects_of(bnkgraph.SWITCH):
            try:
                read = bnksfxswitch.read_sfx_switch(object_)
            except bnksfxswitch.CNodeBaseUnread:  # our layout is exact; only a node base may be unread
                unread += 1
                continue
            assert bnksfxswitch.render_sfx_switch(read, object_.id).payload == object_.payload
            count += 1
    assert count and unread < count / 20
