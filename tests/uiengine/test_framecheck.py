"""The Phoenix files' layout checks (uiengine/framecheck): the context's measure on a frame and two placed files over
each other, each finding with the rectangles it judged; synthetic frames only (the rules are uicore/framerules')."""

from annotoolbox.uicore.drawlist import SDrawItem, SFrame, SPictureRef
from annotoolbox.uicore.matrices import translate
from annotoolbox.uicore.textstyle import STextStyle
from annotoolbox.uiengine import framecheck
from annotoolbox.uiengine.playstate import SSpan


class FakeMeasure:
    """A context that measures every character 10 pixels wide."""

    def text_size(self, text, style, width):
        return 10.0 * len(text), 20.0


class FakeNoFiles:
    """UI files that hold nothing: a placing is named by its file's key."""

    def root(self, key):
        return None


def test_the_contexts_measure_of_a_text_judges_the_frames_labels():
    wide = SDrawItem("text", translate(10, 10), (50.0, 20.0), text="Harbour", style=STextStyle(plane=(50.0, 20.0)))
    (found,) = framecheck.frame_findings(FakeMeasure(), SFrame((1920.0, 1080.0), [wide]))
    assert found.check == "text" and found.signature == ("text", "Harbour", 50)


def test_two_placed_files_over_each_other_are_one_overlap():
    tiles = [SDrawItem("image", translate(x, 0), (300.0, 100.0), picture=SPictureRef("tile", "tile")) for x in (0, 200)]
    spans = [SSpan(((name, None),), name, translate(0, 0), {}, None, (i, i + 1), (0, 0), ())
             for i, name in enumerate(("left", "right"))]  # fmt: skip
    frame = SFrame((1920.0, 1080.0), tiles, spans=spans)
    framecheck.reset()
    (found,) = framecheck.overlap_findings(FakeNoFiles(), "screen", frame)
    assert found.check == "overlap" and found.signature == ("overlap", "file", "left", "file", "right")
    assert found.where == ((0.0, 0.0, 300.0, 100.0), (200.0, 0.0, 500.0, 100.0))
    assert framecheck.frame_keys("screen", frame) == {"screen", "left", "right"}
    framecheck.reset()
