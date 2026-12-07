import pytest
from tests.guiold.guioldfakes import sequence_xml

from annotoolbox.guiold import gui2070, sequences2070


def hover_sequence():
    """Up to 1.1 over the first third (MouseEnter), back by two thirds (MouseExit), as the HUD's hover sequences."""
    return gui2070.parse_sequence(
        sequence_xml([(0, {"ScaleX": 1}), (0.3, {"ScaleX": 1.1}), (0.6, {"ScaleX": 1})],
                     [("MouseEnter", 0.0, 0), ("MouseExit", 0.3, 0)], 300)
    )  # fmt: skip


def test_an_event_plays_from_its_marker_to_the_next_one():
    sequence = hover_sequence()
    assert sequences2070.part_of(sequence, "MouseEnter") == sequences2070.SPart(0.0, 0.3)
    assert sequences2070.part_of(sequence, "mouseexit") == sequences2070.SPart(0.3, 1.0)
    assert sequences2070.part_of(sequence, "MouseDown") is None


def test_a_value_runs_between_its_keys_and_is_held_after_the_last():
    sequence = hover_sequence()
    assert sequences2070.value_at(sequence, "ScaleX", 0.15) == pytest.approx(1.05)
    assert sequences2070.value_at(sequence, "ScaleX", 0.45) == pytest.approx(1.05)
    assert sequences2070.value_at(sequence, "ScaleX", 0.9) == 1.0
    assert sequences2070.value_at(sequence, "Alpha", 0.5) is None


def test_an_offset_key_counts_from_the_value_at_the_start():
    text = (
        "<sequence><duration>500</duration><track><keyframe><properties><time>0</time><Left><valuetype>0</valuetype>"
        "<valueoffset>1024</valueoffset></Left></properties></keyframe><keyframe><properties><time>1</time><Left>"
        "<valuetype>0</valuetype><valueoffset>0</valueoffset></Left></properties></keyframe></track></sequence>"
    )
    sequence = gui2070.parse_sequence(text)
    assert sequences2070.value_at(sequence, "Left", 0.0, 20.0) == 1044.0
    assert sequences2070.value_at(sequence, "Left", 1.0, 20.0) == 20.0


def test_empty_handles_are_linear_and_handles_bend_the_segment():
    assert sequences2070.shaped((0.0, 0.0), (0.0, 0.0), 0.3) == 0.3
    eased_out = sequences2070.shaped((0.0, 0.0), (-0.42, -0.22), 0.5)  # the HUD slide's handle into its middle key
    assert eased_out > 0.5
    assert sequences2070.shaped((0.448, -0.045), (0.0, 0.0), 0.5) < 0.5
    assert sequences2070.shaped((0.2, 0.0), (-0.2, 0.0), 1.0) == pytest.approx(1.0)


def test_a_color_key_is_mixed_per_channel():
    text = (
        "<sequence><duration>1</duration><track><keyframe><properties><time>0</time><RGBColor><R>0</R><G>0</G>"
        "<B>0</B></RGBColor></properties></keyframe><keyframe><properties><time>1</time><RGBColor><R>1</R><G>0.5</G>"
        "<B>0</B></RGBColor></properties></keyframe></track></sequence>"
    )
    assert sequences2070.value_at(gui2070.parse_sequence(text), "RGBColor", 0.5) == pytest.approx((0.5, 0.25, 0.0))
