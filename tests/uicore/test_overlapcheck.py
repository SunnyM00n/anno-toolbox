"""The overlap rule over a placed frame (uicore/overlapcheck): synthetic frames, the mission map tiles of 2026-11-30
among them (docs/ui/phoenix-engine.md, section 0)."""

import pytest

from annotoolbox.uicore import overlapcheck
from annotoolbox.uicore.drawlist import SClip, SDrawItem, SFrame, SPictureRef
from annotoolbox.uicore.matrices import translate
from annotoolbox.uicore.overlapcheck import FILE, LABEL, PICTURE, SScreenPiece
from annotoolbox.uicore.textstyle import STextStyle
from annotoolbox.uiengine.playstate import SSpan


def _picture(x: float, y: float, width: float, height: float, **fields) -> SDrawItem:
    return SDrawItem("image", translate(x, y), (width, height), picture=SPictureRef("pic", "pic"), **fields)


def _span(name: str, first: int, last: int, inner: tuple = ()) -> SSpan:
    return SSpan(((name, None),), name, translate(0, 0), {}, None, (first, last), (0, 0), inner)


def _named(span) -> str:
    return span.key


def test_tiles_over_tiles_are_found_and_tiles_apart_are_not():
    """The chapter tiles of 2026-11-30 as the engine placed them (1080p pixels): before the fix chapter 1 stood 103
    pixels right of the continuous game; after it, the top level's tiles stand apart."""
    before = [
        SScreenPiece(FILE, "Chapter0", (394, 208, 902, 293)),
        SScreenPiece(FILE, "Chapter1", (497, 211, 1005, 296)),
    ]
    assert overlapcheck.faults(before) == [tuple(before)]
    after = [SScreenPiece(FILE, "Chapter0", (394, 208, 902, 293)), SScreenPiece(FILE, "Chapter1", (1076, 230, 1584, 315)),
             SScreenPiece(FILE, "Chapter4", (1151, 475, 1659, 560))]  # fmt: skip
    assert overlapcheck.faults(after) == []


def test_two_object_menu_panels_of_one_host_are_alternatives():
    """The helper library shows one object menu panel at a time, so two of one host are never over each other."""
    production = SScreenPiece(FILE, "om_production", (1536, 500, 1920, 1080), "production-instance")
    media = SScreenPiece(FILE, "om_media", (1536, 703, 1920, 1080), "media-instance")
    bar = SScreenPiece(FILE, "WarInfoData", (1500, 600, 1700, 720), "bar-instance")
    found = overlapcheck.faults([production, media, bar], frozenset({"production-instance", "media-instance"}))
    assert found == [(production, bar), (media, bar)]  # a piece of 117's beside them still counts


def test_layered_pairs_are_no_fault_and_a_piece_the_game_places_is_no_piece():
    """The info bar and the strip that slides out from under it (laid so by design); an incident row whose position
    the game writes is left out: the engine places it where the file says (2026-12-01, the HUD host)."""
    bar = SScreenPiece(FILE, "infobar", (2, 2, 519, 73), "bar-instance")
    strip = SScreenPiece(FILE, "deposits", (343, 33, 987, 68), "strip-instance")
    other = SScreenPiece(FILE, "menubar", (400, 40, 600, 100), "other-instance")
    layered = frozenset({frozenset({"bar-instance", "strip-instance"})})
    assert overlapcheck.faults([bar, strip]) == [(bar, strip)]
    assert overlapcheck.faults([bar, strip], layered=layered) == []
    assert overlapcheck.faults([bar, other], layered=layered) == [(bar, other)]  # only that pair
    items = [_picture(0, 0, 500, 70), _picture(300, 30, 100, 50)]
    frame = SFrame((1920.0, 1080.0), items, spans=[_span("bar", 0, 1), _span("row", 1, 2)])
    assert [piece.name for piece in overlapcheck.pieces(frame, _named)] == ["bar", "row"]
    assert [piece.name for piece in overlapcheck.pieces(frame, _named, frozenset({"row"}))] == ["bar"]


def test_a_label_cut_by_a_neighbour_is_found_and_a_frame_holding_its_label_is_not():
    frame = SScreenPiece(PICTURE, "frame", (0, 0, 300, 80))
    held = SScreenPiece(LABEL, "Title", (20, 10, 200, 30))
    cut = SScreenPiece(LABEL, "C.O.R.E.", (250, 10, 400, 30))
    assert not overlapcheck.is_fault(frame, held)  # a frame and the label on it
    assert overlapcheck.is_fault(frame, cut)
    tile = SScreenPiece(FILE, "Chapter2", (380, 0, 700, 80))
    assert overlapcheck.is_fault(cut, tile)


def test_pictures_of_one_screen_may_overlap_and_an_edge_is_no_overlap():
    bar = SScreenPiece(PICTURE, "bar", (0, 0, 500, 40))
    line = SScreenPiece(PICTURE, "line", (450, 20, 900, 22))
    assert not overlapcheck.is_fault(bar, line)  # art layers its bars and lines
    left, right = SScreenPiece(FILE, "a", (0, 0, 100, 50)), SScreenPiece(FILE, "b", (98.5, 0, 200, 50))
    assert not overlapcheck.is_fault(left, right)  # within OVERLAP_PX: a file's rounding


def test_a_mask_narrows_its_piece_and_a_faint_or_mask_item_is_no_piece():
    clip = SClip(translate(0, 0), (50.0, 50.0))
    assert overlapcheck.item_rect(_picture(0, 0, 100, 100, clips=[clip])) == (0, 0, 50, 50)
    assert overlapcheck.item_rect(_picture(60, 0, 10, 10, clips=[clip])) is None  # masked away
    assert overlapcheck.item_rect(_picture(0, 0, 10, 10, alpha=0.02)) is None  # a hover glow at rest
    assert overlapcheck.item_rect(_picture(0, 0, 10, 10, is_mask=True)) is None


def test_a_label_counts_only_its_text_as_aligned_in_its_box():
    style = STextStyle(align=1, shown=(100.0, 20.0))
    text = SDrawItem("text", translate(0, 0), (300.0, 20.0), text="Campaign", style=style)
    assert overlapcheck.item_rect(text) == (100, 0, 200, 20)
    right = SDrawItem("text", translate(0, 0), (300.0, 20.0), text="x", style=STextStyle(align=2, shown=(50.0, 20.0)))
    assert overlapcheck.item_rect(right) == (250, 0, 300, 20)


class FakePictures:
    """``uiengine.pictures.CPictures`` with one picture per image asset, by key."""

    def __init__(self, by_asset: dict) -> None:
        self.m_by_asset = by_asset

    def get(self, ref=None, size_px=(0.0, 0.0)):
        return self.m_by_asset.get(ref.origin)


def _texture(key: str, alpha_rows: list[int], width: int = 8):
    """A picture whose rows have the alpha ``alpha_rows`` (top first)."""
    np = pytest.importorskip("numpy")
    from annotoolbox.uicore.picturedecode import SPicture

    rgba = np.zeros((len(alpha_rows), width, 4), dtype=np.uint8)
    rgba[:, :, 3] = np.array(alpha_rows, dtype=np.uint8)[:, None]
    return SPicture(key, rgba)


def test_a_title_over_the_faint_top_glow_is_no_fault_and_one_over_the_bar_is():
    """Every menu screen's title (2026-12-01): a top deco layer is a glow of at most 12 / 255 over the screen's top
    100 pixels, and the title label at y 56 to 109 stood on it; judged by its box the pair was a fault. A bar opaque in
    its top half meets a label below that half no more, and one reaching into it still does."""
    glow = SDrawItem("image", translate(0, 0), (1920.0, 100.0), picture=SPictureRef("glow", "glow"))
    bar = SDrawItem("image", translate(0, 0), (1920.0, 100.0), picture=SPictureRef("bar", "bar"))
    parts = overlapcheck.CShownParts(
        FakePictures({"glow": _texture("glow", [12] * 10), "bar": _texture("bar", [255] * 5 + [0] * 5)})
    )
    title = SScreenPiece(LABEL, "Mission map", (477.0, 56.0, 700.0, 109.0))
    on_glow = [SScreenPiece(PICTURE, "glow", (0.0, 0.0, 1920.0, 100.0), item=glow), title]
    assert overlapcheck.faults(on_glow) == [tuple(on_glow)]  # the box alone: what the check said before
    assert parts(glow) is None and overlapcheck.faults(on_glow, shown_part=parts) == []
    on_bar = [SScreenPiece(PICTURE, "bar", (0.0, 0.0, 1920.0, 100.0), item=bar), title]
    assert parts(bar) == (0.0, 0.0, 1.0, 0.5) and overlapcheck.faults(on_bar, shown_part=parts) == []
    low_bar = SScreenPiece(PICTURE, "bar", (0.0, 0.0, 1920.0, 100.0), item=bar)
    reaching = SScreenPiece(LABEL, "Game Settings", (477.0, 40.0, 700.0, 120.0))
    ((shown_bar, label),) = overlapcheck.faults([low_bar, reaching], shown_part=parts)
    assert shown_bar.rect == (0.0, 0.0, 1920.0, 50.0) and label is reaching


def test_a_picture_the_game_lacks_or_one_cut_from_its_texture_counts_whole():
    parts = overlapcheck.CShownParts(FakePictures({}))
    item = SDrawItem("image", translate(10, 20), (100.0, 50.0), picture=SPictureRef("missing", "missing"))
    assert parts(item) == overlapcheck.WHOLE
    assert overlapcheck.shown_rect(item, (0.0, 0.0, 1.0, 0.5)) == (10, 20, 110, 45)
    nine = SDrawItem(
        "image", translate(10, 20), (100.0, 50.0), picture=SPictureRef("frame", "frame"), nine=(0.1, 0.1, 0.1, 0.1)
    )
    assert overlapcheck.shown_rect(nine, (0.0, 0.0, 1.0, 0.5)) == (10, 20, 110, 70)
    assert overlapcheck.shown_rect(nine, None) is None


def test_a_placed_file_is_one_piece_and_a_screen_sized_one_is_cut_into_its_own():
    """A tile's frame and its label belong to one piece; a page as wide as the screen gives its tiles and labels."""
    items = [
        _picture(0, 0, 1920, 1080),  # the page's background
        _picture(100, 100, 300, 80),  # tile A: its frame ...
        _picture(150, 110, 400, 20),  # ... and its line running past it: still tile A
        _picture(380, 100, 300, 80),  # tile B
        SDrawItem("text", translate(40, 40), (200.0, 30.0), text="Mission map"),
    ]
    page = _span("page", 0, 5, (_span("A", 1, 3), _span("B", 3, 4)))
    screen = overlapcheck.pieces(SFrame((1920.0, 1080.0), items, spans=[page]), _named)
    assert [(piece.kind, piece.name) for piece in screen] == [
        (FILE, "A"), (FILE, "B"), (PICTURE, "pic"), (LABEL, "Mission map")
    ]  # fmt: skip
    assert screen[0].rect == (100, 100, 550, 180)
    (fault,) = overlapcheck.faults(screen)
    assert [piece.name for piece in fault] == ["A", "B"]
    assert overlapcheck.describe(*fault) == "file 'A' and file 'B' overlap by 170 x 80 at (380, 100)"
