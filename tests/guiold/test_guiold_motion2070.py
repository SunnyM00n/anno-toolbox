import pytest
from tests.guiold.guioldfakes import node_of, played_dialog, sequence_xml, window

from annotoolbox.guiold import cards2070, effects2070, gui2070, motion2070


def dialog(tmp_path):
    inner = window("LABEL", "TEXT", 5, 5, 10, 10)
    body = window("BUTTON", "B", 50, 60, 100, 40, "<SCALEX>0.8</SCALEX><SCALEY>0.8</SCALEY>" + inner)
    return played_dialog(tmp_path, body)[1]


def test_an_effect_moves_from_what_the_widget_has_and_holds_its_end(tmp_path):
    root = dialog(tmp_path)
    button = node_of(root, "B")
    motion = motion2070.CMotion()
    motion.play(button, effects2070.SChange({"scale_x": 1.0}, "Linear", 0.1), 1000)
    assert motion.value(button, "scale_x", 1050) == pytest.approx(0.9)
    motion.apply(1050)
    assert float(button.props["SCALEX"]) == pytest.approx(0.9) and motion.is_busy()
    motion.apply(1500)
    assert float(button.props["SCALEX"]) == 1.0 and not motion.is_busy()
    motion.play(button, effects2070.SChange({"scale_x": 0.8}, "Linear", 0.1), 2000)
    assert motion.value(button, "scale_x", 2050) == pytest.approx(0.9)  # from where it was


def test_a_new_effect_on_a_property_replaces_the_running_one_and_stop_keeps_the_value(tmp_path):
    button = node_of(dialog(tmp_path), "B")
    motion = motion2070.CMotion()
    motion.play(button, effects2070.SChange({"alpha": 0.0}, "Linear", 1.0), 0)
    motion.play(button, effects2070.SChange({"alpha": 1.0}, "Linear", 1.0), 500)
    assert motion.value(button, "alpha", 1000) == pytest.approx(0.75)
    motion.stop(button, 1000)
    assert motion.value(button, "alpha", 5000) == pytest.approx(0.75) and not motion.is_busy()


def test_a_move_takes_the_subtree_and_restore_gives_the_design_back(tmp_path):
    root = dialog(tmp_path)
    button, label = node_of(root, "B"), node_of(root, "TEXT")
    before = button.rect, label.rect, dict(button.props)
    motion = motion2070.CMotion()
    motion.play(button, effects2070.SSet({"left": 0.0, "width": 80.0, "tint": "HSV;200;20;100", "visible": False}), 0)
    motion.apply(1)
    assert button.rect[0] == before[0][0] - 50 and button.rect[2] == 80
    assert label.rect[0] == before[1][0] - 50
    assert button.props["COLOR"] == "HSV;200;20;100" and button.props["COLOROPERATION"] == "3" and not button.is_visible
    motion.apply(2)  # applied again from the design, not twice
    assert label.rect[0] == before[1][0] - 50
    motion.restore()
    assert (button.rect, label.rect, button.props) == before and button.is_visible


def test_a_sequence_part_plays_and_keeps_its_last_value(tmp_path):
    button = node_of(dialog(tmp_path), "B")
    sequence = gui2070.parse_sequence(
        sequence_xml([(0, {"ScaleX": 1}), (0.5, {"ScaleX": 2})], [("MouseEnter", 0, 0), ("MouseExit", 0.5, 0)])
    )
    motion = motion2070.CMotion()
    assert motion.play_sequence(button, sequence, "MouseEnter", 0)
    assert motion.value(button, "scale_x", 250) == pytest.approx(1.5)
    assert motion.value(button, "scale_x", 900) == 2.0 and not motion.is_busy()
    assert not motion.play_sequence(button, sequence, "MouseDown", 900)


def test_a_looping_sequence_and_a_looping_effect_keep_running(tmp_path):
    button = node_of(dialog(tmp_path), "B")
    sequence = gui2070.parse_sequence(sequence_xml([(0, {"Alpha": 0}), (1, {"Alpha": 1})], [("Show", 0, 1)]))
    motion = motion2070.CMotion()
    motion.play_sequence(button, sequence, "Show", 0)
    assert motion.value(button, "alpha", 1250) == pytest.approx(0.25) and motion.is_busy()
    motion.play(button, effects2070.rotating(3.141592653589793, 1.0), 0)
    assert motion.value(button, "rotation", 2500) == pytest.approx(450)


def test_a_cards_look_is_applied_over_the_design(tmp_path):
    root = dialog(tmp_path)
    button = node_of(root, "B")
    x = button.rect[0]
    motion = motion2070.CMotion()
    motion.apply(0, {button: cards2070.SCardLook(alpha=0.5, offset=(10.0, 0.0), scale=(0.5, 1.0))})
    assert button.rect[0] == x + 10 and float(button.props["ALPHA"]) == 0.5 and float(button.props["SCALEX"]) == 0.4
    motion.apply(1, {button: cards2070.PLAIN})
    assert button.rect[0] == x and float(button.props["SCALEX"]) == 0.8
