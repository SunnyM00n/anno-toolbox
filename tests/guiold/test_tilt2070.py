import math

import pytest
from tests.guiold.guioldfakes import node_of, played_dialog, sequence_xml, window

from annotoolbox.guiold import cards2070, effects2070, gui2070, motion2070, placed, tilt2070

RECT = (100.0, 50.0, 200.0, 100.0)  # centre (200, 100)


def panel(tmp_path, props="", kids=""):
    body = window("EFFECTPANEL", "E", 100, 50, 200, 100, props + kids)
    root = played_dialog(tmp_path, body)[1]
    return root, node_of(root, "E")


def test_a_flat_panel_has_no_tilt_and_other_widgets_none_at_all(tmp_path):
    root, flat = panel(tmp_path, "<YROT>0.0</YROT><ZVALUE>0.0</ZVALUE>")
    assert tilt2070.tilt_of(flat) is None and tilt2070.tilt_of(root) is None


def test_the_tilt_is_read_from_the_panels_properties(tmp_path):
    _, node = panel(tmp_path, "<XROT>0.1</XROT><YROT>-0.7</YROT><XROTCENTER>-580</XROTCENTER><ZVALUE>30</ZVALUE>")
    tilt = tilt2070.tilt_of(node)
    assert (tilt.x_rot, tilt.y_rot, tilt.pivot, tilt.depth) == (0.1, -0.7, (-580.0, 0.0), 30.0)


def test_a_flat_tilt_with_no_push_maps_every_point_to_itself():
    flat = tilt2070.homography(tilt2070.STilt(), RECT)
    assert flat == pytest.approx(tilt2070.IDENTITY)


def test_a_turn_about_the_vertical_axis_keeps_the_centre_and_makes_the_near_side_larger():
    matrix = tilt2070.homography(tilt2070.STilt(y_rot=0.5), RECT)
    assert tilt2070.project(matrix, 200, 100) == pytest.approx((200, 100))  # the centre is the pivot
    left, right = tilt2070.project(matrix, 100, 50), tilt2070.project(matrix, 300, 50)
    assert left is not None and right is not None
    # a positive turn brings the right side towards the viewer [I: the sign]: its top corner moves up, the far one down
    assert right[1] < 50 < left[1]
    assert 100 < left[0] and right[0] < 300 + 20  # foreshortened about the centre, near side a little wider


def test_the_plane_at_depth_zero_keeps_its_size_and_a_push_back_shrinks_it_towards_the_centre():
    pushed = tilt2070.homography(tilt2070.STilt(depth=0.5), RECT)
    corner = tilt2070.project(pushed, 100, 50)
    assert corner is not None and 100 < corner[0] < 200 and 50 < corner[1] < 100
    distance = 512 / math.tan(0.5)
    assert corner[0] == pytest.approx(200 - 100 * distance / (distance + 0.5 * 512))  # ZVALUE: half heights


def test_a_popups_zvalue_of_minus_a_fifth_zooms_it_to_112_percent():
    near = tilt2070.homography(tilt2070.STilt(depth=-0.2), RECT)
    assert tilt2070.project(near, 300, 100)[0] - 200 == pytest.approx(112.27, abs=0.01)  # 100 px a side, 1.83049 back


def test_the_vanishing_point_moves_where_the_depth_shrinks_towards():
    pushed = tilt2070.homography(tilt2070.STilt(depth=0.5), RECT, vanishing=(0.0, 0.0))
    centre = tilt2070.project(pushed, 200, 100)
    assert centre is not None and centre[0] < 200 and centre[1] < 100


def test_a_pivot_off_the_panel_swings_it_like_a_door():
    matrix = tilt2070.homography(tilt2070.STilt(y_rot=0.7, pivot=(580.0, 0.0)), RECT)
    centre = tilt2070.project(matrix, 200, 100)
    assert centre is not None and abs(centre[0] - 200) > 50  # the centre moved: it is not the pivot


def test_a_corner_behind_the_camera_has_no_outline():
    behind = tilt2070.homography(tilt2070.STilt(depth=-4.0), RECT)
    assert tilt2070.outline(behind, RECT) is None
    assert tilt2070.outline(tilt2070.IDENTITY, RECT) == RECT


def test_homographies_compose_with_the_first_applied_innermost_and_affine_matrices_convert():
    shift = tilt2070.from_affine((1.0, 0.0, 0.0, 1.0, 10.0, 20.0))
    double = tilt2070.from_affine((2.0, 0.0, 0.0, 2.0, 0.0, 0.0))
    both = tilt2070.compose(double, shift)  # the shift first
    assert tilt2070.project(both, 1, 1) == pytest.approx((22, 42))


def test_the_painters_order_is_the_transpose():
    matrix = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0)
    assert tilt2070.qt_order(matrix) == (1.0, 4.0, 7.0, 2.0, 5.0, 8.0, 3.0, 6.0, 9.0)


def test_a_vanishing_window_is_found_by_its_unique_id():
    tilt = tilt2070.STilt(depth=1.0, vanishing_window=7)

    screen = (0.0, 0.0, 40.0, 20.0)
    assert tilt2070.vanishing_of(tilt, lambda uid: screen if uid == 7 else None) == (20.0, 10.0)
    assert tilt2070.vanishing_of(tilt, lambda _uid: None) is None
    assert tilt2070.vanishing_of(tilt2070.STilt(depth=1.0), lambda _uid: screen) is None


def test_a_vanishing_window_inside_a_scaled_parent_counts_where_it_is_drawn(tmp_path):
    named = window("PANEL", "W", 100, 100, 40, 40, "<UNIQUEID>7</UNIQUEID>")
    parent = window("PANEL", "P", 20, 10, 200, 200, "<SCALEX>0.5</SCALEX><SCALEY>0.5</SCALEY>" + named)
    tilted = window(
        "EFFECTPANEL", "E", 100, 50, 200, 100, "<ZVALUE>0.5</ZVALUE><VANISHINGPOINTWINDOW>7</VANISHINGPOINTWINDOW>"
    )
    root = played_dialog(tmp_path, parent + tilted)[1]
    entry = {entry.node.name: entry for entry in placed.frame_of(root)}["E"]
    assert placed.screen_rects(root)[7] == pytest.approx(
        (70, 60, 20, 20)
    )  # not the design rectangle (120, 110, 40, 40)
    expected = tilt2070.homography(tilt2070.STilt(depth=0.5, vanishing_window=7), RECT, (80.0, 70.0))
    assert entry.projection == pytest.approx(expected)


def test_the_frame_gives_a_tilted_panel_and_its_children_the_projection(tmp_path):
    kid = window("LABEL", "KID", 10, 10, 50, 20)
    root, node = panel(tmp_path, "<YROT>0.5</YROT>", kid)
    entries = {entry.node.name: entry for entry in placed.frame_of(root)}
    assert entries["F"].projection is None
    assert entries["E"].projection is not None and entries["KID"].projection == entries["E"].projection
    assert entries["E"].drawn != node.rect  # the bounds follow the tilt
    assert entries["E"].drawn[2] < node.rect[2] * 1.2  # foreshortened, not stretched


def test_a_nested_tilt_follows_its_parents(tmp_path):
    inner = window("EFFECTPANEL", "IN", 0, 0, 50, 50, "<YROT>0.3</YROT>")
    root, _ = panel(tmp_path, "<YROT>0.5</YROT>", inner)
    entries = {entry.node.name: entry for entry in placed.frame_of(root)}
    assert entries["IN"].projection != entries["E"].projection


def test_a_panel_behind_the_camera_is_not_drawn_with_its_children(tmp_path):
    kid = window("LABEL", "KID", 10, 10, 50, 20)
    root, _ = panel(tmp_path, "<ZVALUE>-5</ZVALUE>", kid)
    assert {entry.node.name for entry in placed.frame_of(root)} == {"F"}


def test_a_popups_flip_effect_writes_the_panels_tilt_and_restore_gives_it_back(tmp_path):
    root, node = panel(tmp_path)
    motion = motion2070.CMotion()
    motion.play(node, effects2070.SHARED["MainMenuUtils.PresentPopup"].effect, 0)
    motion.apply(1)  # the first, instant leg: -1.67
    assert float(node.props["YROT"]) == pytest.approx(-1.67, abs=0.01)
    motion.apply(300)
    assert -1.67 < float(node.props["YROT"]) < 0.5  # the back curve overshoots 0 on its way
    assert tilt2070.tilt_of(node) is not None
    motion.apply(5000)
    assert float(node.props["YROT"]) == 0.0
    motion.restore()
    assert "YROT" not in node.props


def test_a_sequence_plays_the_tilts_and_the_push(tmp_path):
    _, node = panel(tmp_path)
    sequence = gui2070.parse_sequence(
        sequence_xml([(0, {"YRot": -1.57, "ZValue": 0}), (1, {"YRot": 1.57, "ZValue": 100})], [("Show", 0, 0)])
    )
    motion = motion2070.CMotion()
    motion.play_sequence(node, sequence, "Show", 0)
    assert motion.value(node, "y_rotation", 500) == pytest.approx(0.0, abs=0.05)
    assert motion.value(node, "z_value", 500) == pytest.approx(50.0, abs=5)


def test_a_cards_tilt_is_written_into_the_panel_and_leaves_with_the_look(tmp_path):
    _, node = panel(tmp_path)
    motion = motion2070.CMotion()
    motion.apply(0, {node: cards2070.SCardLook(tilt=(0.0, 0.8))})
    assert float(node.props["YROT"]) == 0.8 and tilt2070.tilt_of(node) is not None
    motion.apply(1, {node: cards2070.PLAIN})
    assert tilt2070.tilt_of(node) is None


def test_a_card_flip_adds_its_angle_to_the_cards_own_tilt(tmp_path):
    _, node = panel(tmp_path, "<YROT>0.3</YROT><XROT>0.1</XROT>")
    motion = motion2070.CMotion()
    motion.apply(0, {node: cards2070.SCardLook(tilt=(0.2, 0.8))})
    assert float(node.props["YROT"]) == pytest.approx(1.1) and float(node.props["XROT"]) == pytest.approx(0.3)
    motion.apply(1, {node: cards2070.SCardLook(tilt=(0.2, 0.8))})  # again from the design, not on top of itself
    assert float(node.props["YROT"]) == pytest.approx(1.1)
    motion.apply(2, {node: cards2070.PLAIN})
    assert float(node.props["YROT"]) == 0.3
