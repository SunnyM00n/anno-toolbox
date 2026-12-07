from tests.guiold.guioldfakes import node_of, played_dialog, window

from annotoolbox.guiold import focus2070


def stops(tmp_path, accept=""):
    body = (
        window("BUTTON", "C", 0, 0, 40, 20, "<TABSTOP>1</TABSTOP><TABINDEX>3</TABINDEX>")
        + window("BUTTON", "A", 0, 30, 40, 20, "<TABSTOP>1</TABSTOP><TABINDEX>1</TABINDEX>")
        + window("BUTTON", "B", 0, 60, 40, 20, "<TABSTOP>1</TABSTOP><TABINDEX>1</TABINDEX>")
        + window("BUTTON", "OFF", 0, 90, 40, 20, "<TABSTOP>1</TABSTOP><DISABLE>1</DISABLE>")
        + window("BUTTON", "PLAIN", 0, 120, 40, 20)
        + accept
    )
    return played_dialog(tmp_path, body)[1]


def usable(node):
    return not node.props.get("DISABLE")


def shown(node):
    return node.is_visible


def test_tab_visits_the_stops_by_index_then_tree_order_and_a_disabled_one_too(tmp_path):
    root = stops(tmp_path)
    order = focus2070.tab_order(root, shown)
    assert [node.name for node in order] == ["OFF", "A", "B", "C"]  # OFF: index 0, enabled is not tested; PLAIN no stop


def test_tab_sorts_each_parent_by_index_then_zorder_and_goes_depth_first(tmp_path):
    stop = "<TABSTOP>1</TABSTOP>"
    inner = window("BUTTON", "IN2", 0, 0, 10, 10, stop + "<TABINDEX>2</TABINDEX>") + window(
        "BUTTON", "IN1", 0, 0, 10, 10, stop + "<TABINDEX>1</TABINDEX>"
    )
    body = (
        window("BUTTON", "LAST", 0, 0, 10, 10, stop + "<TABINDEX>5</TABINDEX>")
        + window("PANEL", "BOX", 0, 0, 50, 50, "<TABINDEX>2</TABINDEX>" + inner)
        + window("BUTTON", "Z9", 0, 0, 10, 10, stop + "<TABINDEX>1</TABINDEX><ZORDER>9</ZORDER>")
        + window("BUTTON", "Z1", 0, 0, 10, 10, stop + "<TABINDEX>1</TABINDEX><ZORDER>1</ZORDER>")
    )
    root = played_dialog(tmp_path, body)[1]
    order = focus2070.tab_order(root, shown)
    # the children of F by TABINDEX then ZORDER: Z1, Z9, BOX (its stops IN1, IN2), LAST
    assert [node.name for node in order] == ["Z1", "Z9", "IN1", "IN2", "LAST"]


def test_tab_skips_widgets_that_are_not_shown_and_their_children(tmp_path):
    stop = "<TABSTOP>1</TABSTOP>"
    body = window("PANEL", "BOX", 0, 0, 50, 50, window("BUTTON", "IN", 0, 0, 10, 10, stop)) + window(
        "BUTTON", "OUT", 0, 0, 10, 10, stop
    )
    root = played_dialog(tmp_path, body)[1]
    box = node_of(root, "BOX")
    order = focus2070.tab_order(root, lambda node: node is not box)
    assert [node.name for node in order] == ["OUT"]


def test_step_goes_round_the_ring_and_back(tmp_path):
    root = stops(tmp_path)
    order = focus2070.tab_order(root, shown)
    off, a, b, c = (node_of(root, name) for name in ("OFF", "A", "B", "C"))
    assert focus2070.step(order, None) is off and focus2070.step(order, None, True) is c
    assert focus2070.step(order, a) is b and focus2070.step(order, c) is off
    assert focus2070.step(order, a, True) is off and focus2070.step(order, off, True) is c
    assert focus2070.step([], None) is None


def test_return_and_escape_press_the_buttons_the_frame_names(tmp_path):
    named = "<ACCEPTBUTTON>B</ACCEPTBUTTON><CANCELBUTTON>C</CANCELBUTTON>"
    root = stops(tmp_path, named)
    assert focus2070.key_button(root, "Return", usable).name == "B"
    assert focus2070.key_button(root, "Escape", usable).name == "C"
    assert focus2070.key_button(root, "Space", usable) is None


def test_a_button_that_checks_the_key_answers_when_the_frame_names_none(tmp_path):
    body = window("BUTTON", "PLAIN") + window("BUTTON", "GO", 0, 30, 40, 20, "<BUTTON_CHECKENTER>1</BUTTON_CHECKENTER>")
    root = played_dialog(tmp_path, body)[1]
    assert focus2070.key_button(root, "Return", usable).name == "GO"
    assert focus2070.key_button(root, "Escape", usable) is None
    off = window("BUTTON", "GO", 0, 0, 40, 20, "<BUTTON_CHECKENTER>1</BUTTON_CHECKENTER><DISABLE>1</DISABLE>")
    assert focus2070.key_button(played_dialog(tmp_path / "b", off)[1], "Return", usable) is None
