"""The layout checks on a placed frame (uiengine/framecheck): a text wider than its box, a picture past a screen-sized
frame, two placed files over each other, each finding with the rectangles it judged; synthetic frames only."""

from annotoolbox.uiengine import framecheck
from annotoolbox.uiengine.labels import STextStyle
from annotoolbox.uiengine.layouttypes import SDrawItem, SFrame
from annotoolbox.uiengine.matrices import translate
from annotoolbox.uiengine.playstate import SSpan


class FakeMeasure:
    """A context that measures every character 10 pixels wide."""

    def text_size(self, text, style, width):
        return 10.0 * len(text), 20.0


class FakeNoFiles:
    """UI files that hold nothing: a placing is named by its file's key."""

    def root(self, key):
        return None


def test_text_wider_than_its_box_is_found_and_a_wrapping_or_cutting_label_is_not():
    assert framecheck.text_overflow(110, 100, is_wrapping=False, cut="")
    assert not framecheck.text_overflow(100.5, 100, is_wrapping=False, cut="")
    assert not framecheck.text_overflow(300, 100, is_wrapping=True, cut="")
    assert not framecheck.text_overflow(300, 100, is_wrapping=False, cut="ellipsis")
    assert not framecheck.text_overflow(300, 0, is_wrapping=False, cut="")


def test_a_picture_past_a_screen_sized_frame_is_found_and_a_widgets_glow_is_not():
    screen = (1920.0, 1080.0)
    assert framecheck.outside((0, 0, 1990, 100), screen)
    assert framecheck.outside((-30, 0, 100, 100), screen)
    assert not framecheck.outside((-4, -4, 100, 100), screen)
    assert not framecheck.outside((-30, -30, 100, 100), (60.0, 76.0))


def test_a_frame_gives_its_findings_with_what_they_judged():
    style = STextStyle(plane=(50.0, 20.0))
    wide = SDrawItem("text", translate(10, 10), (50.0, 20.0), text="Harbour", style=style)
    made_up = SDrawItem("text", translate(10, 40), (50.0, 20.0), text=framecheck.PLACEHOLDER, style=style)
    past = SDrawItem("image", translate(1900, 0), (100.0, 50.0), image="pic")
    frame = SFrame((1920.0, 1080.0), [wide, made_up, past], notes=["a note"])
    found = framecheck.frame_findings(FakeMeasure(), frame)
    assert [finding.check for finding in found] == ["note", "text", "outside"]
    assert found[1].where == ((10.0, 10.0, 60.0, 30.0),) and found[1].signature == ("text", "Harbour", 50)
    assert [finding.check for finding in framecheck.frame_findings(FakeMeasure(), frame, is_placed=True)] == [
        "note", "text"]  # fmt: skip


def test_two_placed_files_over_each_other_are_one_overlap():
    tiles = [SDrawItem("image", translate(x, 0), (300.0, 100.0), image="tile") for x in (0, 200)]
    spans = [SSpan(((name, None),), name, translate(0, 0), {}, None, (i, i + 1), (0, 0), ())
             for i, name in enumerate(("left", "right"))]  # fmt: skip
    frame = SFrame((1920.0, 1080.0), tiles, spans=spans)
    framecheck.reset()
    (found,) = framecheck.overlap_findings(FakeNoFiles(), "screen", frame)
    assert found.check == "overlap" and found.signature == ("overlap", "file", "left", "file", "right")
    assert found.where == ((0.0, 0.0, 300.0, 100.0), (200.0, 0.0, 500.0, 100.0))
    assert framecheck.frame_keys("screen", frame) == {"screen", "left", "right"}
    framecheck.reset()
