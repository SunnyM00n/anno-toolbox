from tests.guiold.guioldfakes import node_of, played_dialog, window

from annotoolbox.guiold import combos2070


def combo(tmp_path):
    return node_of(played_dialog(tmp_path, window("COMBOBOX", "C", 10, 10, 100, 20))[1], "C")


def test_a_click_opens_the_list_and_a_list_without_entries_stays_shut():
    state = combos2070.CCombo()
    state.toggle()
    assert not state.m_is_open
    state.m_items = ["a", "b"]
    state.toggle()
    assert state.m_is_open
    state.toggle()
    assert not state.m_is_open


def test_rows_stand_below_the_box_one_box_high(tmp_path):
    node = combo(tmp_path)
    state = combos2070.CCombo(["a", "b", "c"], m_is_open=True)
    assert combos2070.row_rect(node, 1) == (10, 50, 100, 20)
    assert [state.row_at(node, 50, y) for y in (15, 35, 55, 75, 95)] == [None, 0, 1, 2, None]
    state.m_is_open = False
    assert state.row_at(node, 50, 35) is None


def test_selecting_a_row_closes_the_list_and_reports_a_change_only_once():
    state = combos2070.CCombo(["a", "b"], m_is_open=True)
    assert state.select(1) and state.m_selected == 1 and not state.m_is_open
    state.m_is_open = True
    assert not state.select(1) and not state.m_is_open
    assert not state.select(5) and state.m_selected == 1


def test_the_arrow_keys_step_and_stop_at_the_ends():
    state = combos2070.CCombo(["a", "b"])
    assert state.step(1) and state.m_selected == 0  # from none, forward takes the first
    assert state.step(1) and state.m_selected == 1
    assert not state.step(1) and state.m_selected == 1
    assert state.step(-1) and state.m_selected == 0 and not state.step(-1)
    assert not combos2070.CCombo().step(1)
