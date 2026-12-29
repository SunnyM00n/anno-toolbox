"""The reference backend (uiedit/linearcanvas) on synthetic frames: colours and pictures in linear light, premultiplied
floats in the UI target, glyphs drawn from their curves, soft masks over a float layer, pictures saved and read."""

import numpy as np
import pytest
from tests import fontfiles

from annotoolbox.formats import slugread, slugwrite, ttfread
from annotoolbox.uicore import lightspace
from annotoolbox.uicore.drawlist import EBlend, SPictureRef
from annotoolbox.uicore.picturedecode import SPicture
from annotoolbox.uicore.textruns import STextRun
from annotoolbox.uicore.textstyle import STextStyle
from annotoolbox.uiedit import phoenixdraw
from annotoolbox.uiengine import layout
from annotoolbox.uiengine.glyphcover import CGlyphFace
from annotoolbox.uiengine.pictures import CPictures

LINEAR_128 = 0.2158605  # the display value 128 in linear light


@pytest.fixture(scope="module")
def linearcanvas(qt):
    from annotoolbox.uiedit import linearcanvas

    return linearcanvas


class FakePictures(CPictures):
    """One picture for every image asset."""

    def __init__(self, picture: SPicture) -> None:
        self.m_picture = picture

    def get(self, ref, size_px=None):
        return self.m_picture


def test_a_flat_tile_lands_premultiplied_in_linear_light(linearcanvas):
    tile = layout.SDrawItem("image", layout.IDENTITY, (10.0, 10.0), (128, 128, 128), alpha=0.5)
    frame = layout.SFrame((20.0, 10.0), [tile])
    target = linearcanvas.render_target([frame], None, (40, 20), phoenixdraw.DRAWING)
    # a missing picture's tile is the item's colour times the stand-in grey (picturedecode.MISSING)
    expected = lightspace.tint((128 * 90 // 255, 128 * 90 // 255, 128 * 110 // 255)) * 0.5
    assert target[5, 5, :3] == pytest.approx(expected, abs=2e-3) and target[5, 5, 3] == pytest.approx(0.5, abs=2e-3)
    assert target[5, 30].tolist() == [0.0, 0.0, 0.0, 0.0]  # the window's other half: the cleared target


def test_a_picture_is_tinted_and_blended_in_linear_light(linearcanvas):
    pixels = np.full((4, 4, 4), 255, np.uint8)
    picture = SPicture("white", pixels)
    under = layout.SDrawItem("image", layout.IDENTITY, (8.0, 8.0), (128, 128, 128), picture=SPictureRef("a", "a"))
    over = layout.SDrawItem(
        "image",
        layout.IDENTITY,
        (8.0, 8.0),
        (255, 255, 255),
        alpha=0.5,
        blend=EBlend.ADD,
        picture=SPictureRef("a", "a"),
    )
    target = linearcanvas.render_target(
        [layout.SFrame((8.0, 8.0), [under, over])], FakePictures(picture), (8, 8), phoenixdraw.DRAWING
    )
    assert target[4, 4, 0] == pytest.approx(LINEAR_128 + 0.5, abs=3e-3)  # add: above what 8 bits could hold
    assert target[4, 4, 3] == pytest.approx(1.0, abs=1e-3)


def test_text_is_drawn_from_its_glyph_curves(linearcanvas):
    face = CGlyphFace(slugread.read(slugwrite.write(slugwrite.font_of(ttfread.read(fontfiles.truetype())))))
    style = STextStyle(size=40.0, color=(255, 255, 255), font="font", plane=(100.0, 50.0), face=face)
    text = layout.SDrawItem("text", layout.IDENTITY, (100.0, 50.0), text="H", style=style)
    frame = layout.SFrame((100.0, 50.0), [text])
    target = linearcanvas.render_target([frame], None, (100, 50), phoenixdraw.DRAWING)
    record = slugread.record(face.m_font, face.glyph("H"))
    stem_x = round((record.box[0] + 0.03) * 40.0)
    baseline = face.m_ascent * 40.0
    assert target[round(baseline - 10), stem_x, 3] == pytest.approx(1.0, abs=1e-3)  # inside the stem
    assert target[round(baseline + 8), stem_x, 3] == 0.0  # below the baseline
    assert target[..., 3].max() == pytest.approx(1.0) and target[:, 60:, 3].max() == 0.0


def _drawn(linearcanvas, text: str, **looks) -> np.ndarray:
    face = CGlyphFace(slugread.read(slugwrite.write(slugwrite.font_of(ttfread.read(fontfiles.truetype())))))
    style = STextStyle(size=40.0, color=(255, 255, 255), font="font", plane=(100.0, 50.0), face=face, **looks)
    item = layout.SDrawItem("text", layout.IDENTITY, (100.0, 50.0), text=text, style=style)
    return linearcanvas.render_target([layout.SFrame((100.0, 50.0), [item])], None, (100, 50), phoenixdraw.DRAWING)


def test_a_bold_run_is_wider_in_ink_but_not_in_place_and_an_italic_one_leans(linearcanvas):
    plain = _drawn(linearcanvas, "HH")
    runs = (STextRun("H"), STextRun("H", is_bold=True))
    mixed = _drawn(linearcanvas, "HH", is_html=True, runs=runs)
    columns = np.where(plain[..., 3].max(axis=0) > 0)[0]
    middle = (columns[0] + columns[-1]) // 2
    assert np.allclose(mixed[:, :middle, 3], plain[:, :middle, 3])  # the first run is as before
    assert mixed[:, middle:, 3].sum() > plain[:, middle:, 3].sum() * 1.05  # the second one has more ink
    upright, leaning = _drawn(linearcanvas, "H"), _drawn(linearcanvas, "H", is_italic=True)
    inked = np.where(upright[..., 3].max(axis=1) > 0.5)[0]
    top, bottom = inked[0] + 2, inked[-1] - 2
    shift = np.argmax(leaning[top, :, 3] > 0.5) - np.argmax(upright[top, :, 3] > 0.5)
    assert shift >= 4 and np.argmax(leaning[bottom, :, 3] > 0.5) - np.argmax(upright[bottom, :, 3] > 0.5) <= 2


def test_a_runs_own_color_is_drawn_and_the_labels_where_it_has_none(linearcanvas):
    runs = (STextRun("H"), STextRun("H", color=(255, 0, 0)))
    target = _drawn(linearcanvas, "HH", is_html=True, runs=runs)
    green = target[..., 1].max(axis=0)
    red = target[..., 0].max(axis=0)
    columns = np.where(target[..., 3].max(axis=0) > 0.9)[0]
    assert green[columns[0]] > 0.9 and green[columns[-1]] == 0.0 and red[columns[-1]] > 0.9


def test_a_soft_mask_cuts_a_float_layer(linearcanvas):
    tile = layout.SDrawItem("image", layout.IDENTITY, (40.0, 40.0), (255, 255, 255))
    tile.clips = [
        layout.SClip(layout.translate(20.0, 0.0), (40.0, 40.0), soft={"AlphaThreshold": 0.0, "AlphaGradient": 0.1})
    ]
    target = linearcanvas.render_target([layout.SFrame((60.0, 40.0), [tile])], None, (60, 40), phoenixdraw.DRAWING)
    assert target[20, 10, 3] == 0.0 and target[20, 30, 3] == pytest.approx(1.0, abs=1e-3)


def test_a_faint_picture_keeps_its_alpha_in_floating_point(linearcanvas):
    white = FakePictures(SPicture("white", np.full((4, 4, 4), 255, np.uint8)))
    for alpha in (0.015, 0.96):
        faint = layout.SDrawItem(
            "image", layout.IDENTITY, (8.0, 8.0), (255, 255, 255), alpha=alpha, picture=SPictureRef("a", "a")
        )
        target = linearcanvas.render_target([layout.SFrame((8.0, 8.0), [faint])], white, (8, 8), phoenixdraw.DRAWING)
        assert target[4, 4, 3] == pytest.approx(alpha, rel=1e-3)  # a painter's opacity has eight bits
    tile = layout.SDrawItem("image", layout.IDENTITY, (8.0, 8.0), (255, 255, 255), alpha=0.015)
    target = linearcanvas.render_target([layout.SFrame((8.0, 8.0), [tile])], None, (8, 8), phoenixdraw.DRAWING)
    assert target[4, 4, 3] == pytest.approx(0.015, rel=1e-3)


def test_a_box_covers_the_pixels_whose_centre_it_holds(linearcanvas):
    box = layout.SDrawItem(
        "image", layout.translate(2.6, 0.0), (5.0, 4.0), (255, 255, 255), picture=SPictureRef("a", "a")
    )
    white = FakePictures(SPicture("white", np.full((4, 4, 4), 255, np.uint8)))
    target = linearcanvas.render_target([layout.SFrame((10.0, 4.0), [box])], white, (10, 4), phoenixdraw.DRAWING)
    assert target[2, :, 3].tolist() == [0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0]  # 2.6 to 7.6: no soft edge


def test_a_soft_mask_drops_what_lies_outside_its_rectangle_unless_exclusive(linearcanvas):
    inverse = {"AlphaThreshold": 0.0, "AlphaGradient": 1.0, "InverseThreshold": True}
    for soft, outside in ((inverse, 0.0), ({**inverse, "ExclusiveMask": True}, 1.0)):
        tile = layout.SDrawItem(
            "image", layout.IDENTITY, (40.0, 40.0), (255, 255, 255), picture=SPictureRef("white", "white")
        )
        tile.clips = [
            layout.SClip(layout.translate(20.0, 0.0), (20.0, 40.0), soft=soft, picture=SPictureRef("clear", "clear"))
        ]
        target = linearcanvas.render_target(
            [layout.SFrame((40.0, 40.0), [tile])], FakeMaskPictures(), (40, 40), phoenixdraw.DRAWING
        )
        assert target[20, 30, 3] == pytest.approx(1.0, abs=1e-3)  # inside: the clear mask keeps it (inverted)
        assert target[20, 10, 3] == pytest.approx(outside, abs=1e-3)


class FakeMaskPictures(CPictures):
    """The asset "clear" as a fully transparent picture (an inverted soft mask of it keeps everything), any other as
    a white one."""

    def __init__(self) -> None:
        self.m_clear = SPicture("clear", np.zeros((4, 4, 4), np.uint8))
        self.m_white = SPicture("white", np.full((4, 4, 4), 255, np.uint8))

    def get(self, ref, size_px=None):
        return self.m_clear if ref.origin == "clear" else self.m_white


def test_a_picture_is_saved_and_read_back(linearcanvas, tmp_path):
    rgb = np.zeros((3, 5, 3), np.uint8)
    rgb[1, 2] = (10, 200, 30)
    path = linearcanvas.save_rgb(rgb, tmp_path / "a.png")
    assert np.array_equal(linearcanvas.load_rgb(path), rgb)
    with pytest.raises(OSError, match="not a picture"):
        linearcanvas.load_rgb(tmp_path / "missing.jpg")


def test_a_picture_that_cannot_be_encoded_is_said_and_leaves_no_file(linearcanvas, tmp_path):
    from PySide6.QtGui import QImage

    from annotoolbox.uiedit import canvas

    with pytest.raises(OSError, match="could not be written"):
        canvas.save_png(QImage(), tmp_path / "a.png")  # a null image has nothing to encode
    assert list(tmp_path.iterdir()) == []
    image = QImage(2, 2, QImage.Format.Format_RGB888)
    image.fill(0)
    assert canvas.save_png(image, tmp_path / "sub" / "b.png").read_bytes()[:4] == b"\x89PNG"
