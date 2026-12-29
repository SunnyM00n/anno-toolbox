from tests.guiold.guioldfakes import node_of, played_dialog, window

from annotoolbox.guiold import scroll2070


def box(tmp_path, props="", content=300):
    """A scroll box as ``SCROLLBOX_TEMPLATE`` makes it (bar mode 2) unless the test names the mode itself."""
    inner = window("PANEL", "CONTENT", 0, 0, 100, content)
    mode = "" if "<SCROLLBAR_VERT>" in props else "<SCROLLBAR_VERT>2</SCROLLBAR_VERT>"
    body = window("SCROLLBOX", "BOX", 0, 0, 100, 100, mode + props + inner)
    root = played_dialog(tmp_path, body)[1]
    return root, scroll2070.CScroll(node_of(root, "BOX"))


def test_the_content_reaches_as_far_as_its_children(tmp_path):
    _, scroll = box(tmp_path)
    assert scroll.reach("vert") == 200 and scroll.reach("horz") == 0


def test_a_box_starts_scrolled_where_its_properties_say_and_not_past_its_content(tmp_path):
    _, scroll = box(tmp_path, "<SCROLLY>40</SCROLLY>")
    assert scroll.m_offset == [0.0, 40.0]
    _, past = box(tmp_path, "<SCROLLY>9999</SCROLLY>")
    assert past.m_offset == [0.0, 200.0]


def test_a_wheel_notch_moves_a_step_and_stops_at_the_ends(tmp_path):
    _, scroll = box(tmp_path, "<SCROLLBAR_VERT_STEP_SIZE>30</SCROLLBAR_VERT_STEP_SIZE>")
    assert scroll.wheel(-1)  # towards the user: the content moves up
    assert scroll.m_offset == [0.0, 30.0]
    assert scroll.wheel(-100) and scroll.m_offset[1] == 200
    assert not scroll.wheel(-1)
    assert scroll.wheel(1) and scroll.m_offset[1] == 170
    assert scroll.wheel(100) and scroll.m_offset[1] == 0 and not scroll.wheel(1)


def test_a_box_naming_no_step_moves_the_fallback_step(tmp_path):
    _, scroll = box(tmp_path)
    scroll.wheel(-1)
    assert scroll.m_offset[1] == scroll2070.FALLBACK_STEP


def test_bars_show_by_their_mode(tmp_path):
    _, short = box(tmp_path, content=60)
    assert not short.is_shown("vert")  # 2 shows a bar only when the content is longer
    _, never = box(tmp_path, "<SCROLLBAR_VERT>0</SCROLLBAR_VERT>")
    assert not never.is_shown("vert") and not never.can_scroll("vert") and not never.wheel(-1)
    _, always = box(tmp_path, "<SCROLLBAR_VERT>1</SCROLLBAR_VERT>", content=60)
    assert always.is_shown("vert") and not always.can_scroll("vert")  # shown, nothing to move
    _, needed = box(tmp_path)
    assert needed.is_shown("vert") and not needed.is_shown("horz")


def test_a_box_naming_no_bar_mode_shows_none(tmp_path):
    """``DEFAULT_TEMPLATE`` sets ``SCROLLBAR_VERT`` and ``_HORZ`` to 0 [F]."""
    body = window("SCROLLBOX", "BOX", 0, 0, 100, 100, window("PANEL", "CONTENT", 0, 0, 100, 300))
    scroll = scroll2070.CScroll(node_of(played_dialog(tmp_path, body)[1], "BOX"))
    assert scroll2070.bar_mode(scroll.m_node, "vert") == scroll2070.NEVER
    assert not scroll.is_shown("vert") and not scroll.can_scroll("vert")


def test_a_scrolled_box_shifts_its_children_not_itself(tmp_path):
    root, scroll = box(tmp_path)
    scroll.wheel(-1)
    assert scroll.shifts() == {node_of(root, "CONTENT"): (-0.0, -scroll2070.FALLBACK_STEP)}
    scroll.wheel(100)
    assert scroll.shifts() == {}
