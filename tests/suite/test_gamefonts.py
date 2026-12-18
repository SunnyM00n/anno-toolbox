"""The game's fonts read from the install: the registry and its fallback, 2205's font references and descriptors, the Texts
app's face, the old interface's font tables. Every font is one the test makes (tests/fakefont.py), none is a game's."""

from __future__ import annotations

import os
import struct
from fnmatch import fnmatch

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication
from tests.suite.suitefakes import make_ttf
from tests.textedit.texteditfakes import FakeFontChain

from annotoolbox.flashui import fonts2205, uirender
from annotoolbox.formats import feuread, ffdread
from annotoolbox.guiold import fontsloca
from annotoolbox.suite import gamefonts
from annotoolbox.textedit import fontchain, fontcover, textfont


@pytest.fixture(scope="module", autouse=True)
def app():
    return QApplication.instance() or QApplication([])


class FakeGameFiles:
    """Files by path, read the way the installs are (``read`` raises ``KeyError`` for a file that is not there)."""

    def __init__(self, files: dict[str, bytes]) -> None:
        self.files = files

    def read(self, path: str) -> bytes:
        return self.files[path]

    def exists(self, path: str) -> bool:
        return path in self.files

    def glob(self, pattern: str) -> list[str]:
        return [p for p in self.files if fnmatch(p, pattern)]


def test_the_registry_loads_a_font_once_per_content_and_says_why_one_is_missing():
    tree = FakeGameFiles(
        {"data/a.ttf": make_ttf("Registry Face"), "data/copy.ttf": make_ttf("Registry Face"), "data/bad.ttf": b"junk"}
    )
    registry = gamefonts.CFontRegistry(tree.read)
    first = registry.face("DATA\\A.ttf")  # any case, either slash
    assert first.loaded and first.family == "Registry Face"
    assert registry.face("data/copy.ttf").family == first.family  # the same bytes are not registered twice
    assert not registry.face("data/missing.ttf").loaded and not registry.face("data/bad.ttf").loaded
    notes = registry.notes()
    assert len(notes) == 2 and "data/missing.ttf" in notes[0] and "data/bad.ttf" in notes[1]
    assert registry.loaded == 2


def _ffd(family: str, codes: list[int], picture: str = "Test_Default_1.png") -> bytes:
    """A font descriptor in the layout of the shipped ones (docs/formats/anno2205-ui-format.md)."""
    n = len(codes)
    name = family.encode()
    # the font tag: id, flags (layout, wide codes), language, name, glyph count, offsets, code table offset, one byte
    # per shape, the codes, the vertical metrics, the advances, empty bounds and no kerning
    font = struct.pack("<HBBB", 4093, 0x84, 1, len(name)) + name + struct.pack("<H", n)
    font += b"".join(struct.pack("<H", 2 * n + 2 + k) for k in range(n)) + struct.pack("<H", 3 * n + 2) + bytes(n)
    font += b"".join(struct.pack("<H", c) for c in codes) + struct.pack("<hhh", 21460, 5560, 6540)
    font += b"".join(struct.pack("<h", 5000 + k) for k in range(n)) + bytes(n) + struct.pack("<H", 0)
    out = struct.pack("<BHBHH", 9, 9600, 1, n, 32) + bytes(32) + struct.pack("<I", len(font)) + font
    out += picture.encode() + b"\x00"
    for k, code in enumerate(codes):
        out += struct.pack("<HB4f4h", code, 0, 0.25 * k, 0.5, 0.25 * k + 0.125, 0.75, -1, 2, 30, 40)
    return out + struct.pack("<H", 1)


def test_a_font_descriptor_gives_its_family_picture_glyph_rectangles_and_advances():
    desc = ffdread.read(_ffd("Roboto Light", [0x20, 0x41, 0x42]))
    assert (desc.family, desc.picture, len(desc.glyphs)) == ("Roboto Light", "Test_Default_1.png", 3)
    assert (desc.version, desc.size, desc.ascent, desc.descent, desc.leading) == (9, 9600, 21460, 5560, 6540)
    assert (desc.kerning_count, desc.distance_field, desc.bold, desc.pictures) == (0, 1, False, ("Test_Default_1.png",))
    assert desc.has("A") and not desc.has("z")
    assert desc.glyphs[1].uv == (0.25, 0.5, 0.375, 0.75) and desc.glyphs[1].box == (-1, 2, 30, 40)
    assert (desc.advance("A"), desc.advance("B"), desc.advance("z")) == (5001, 5002, None)


def test_a_font_descriptor_that_does_not_follow_the_layout_is_refused():
    good = _ffd("X", [1, 2])
    cases = {
        "short": b"short",
        "zeros": b"\x00" * 64,
        "cut": good[:-40],
        "version": bytes([6]) + good[1:],
        "tag past the end": good[: 8 + 32] + struct.pack("<I", 9999) + good[8 + 32 + 4 :],
        "picture without end": good.replace(b"Test_Default_1.png\x00", b"Test_Default_1.png!"),
        "cut font tag": good[: 8 + 32] + struct.pack("<I", 4) + good[8 + 32 + 4 :],
    }
    for broken in cases.values():
        with pytest.raises(ValueError, match=r"font descriptor|font tag|picture|glyph|longer"):
            ffdread.read(broken)


def test_a_glyph_rectangle_keeps_every_byte_of_its_floats():
    raw = bytearray(_ffd("Roboto", [0x41]))
    record = len(raw) - 2 - ffdread.RECORD  # the last two bytes follow the only glyph
    raw[record + 3 : record + 19] = struct.pack("<4f", 0.3, 0.1, 0.7, 0.9)
    assert ffdread.read(bytes(raw)).glyphs[0].uv == struct.unpack("<4f", struct.pack("<4f", 0.3, 0.1, 0.7, 0.9))


class FakeUiFiles:
    """What ``CFonts2205`` asks of ``CUiFiles``: the file bytes, and None for a file that is not there."""

    def __init__(self, files: dict[str, bytes]) -> None:
        self.files = files

    def read(self, path: str) -> bytes | None:
        return self.files.get(path)

    def file(self, path: str) -> bytes:
        return self.files[path]


def _roboto_install(ttf: bool = True) -> FakeUiFiles:
    files = {
        "data/ui/roboto_light_default.ffd": _ffd("Roboto Light", [0x41]),
        "data/ui/roboto_default.ffd": _ffd("Roboto", [0x41]),
        "data/ui/roboto_medium_default.ffd": _ffd("Roboto Medium", [0x41]),
        "data/ui/arial_default.ffd": _ffd("Arial", [0x41]),
    }
    if ttf:
        files["data/ui/chromium/roboto-light.ttf"] = make_ttf("Roboto Test Face")
        files["data/ui/chromium/roboto-regular.ttf"] = make_ttf("Roboto Test Face")
    return FakeUiFiles(files)


def _ref(file: str, name: str) -> feuread.SFontRef:
    return feuread.SFontRef(1, file, name, 0, ())


def test_a_roboto_reference_draws_in_the_installs_truetype_file_and_other_faces_stand_in_with_a_reason():
    fonts = fonts2205.CFonts2205(_roboto_install())
    light = fonts.choose(_ref("Roboto_Light_Default.ffd", "Roboto Light"))
    assert (light.family, light.weight, light.is_real) == ("Roboto Test Face", 300, True)
    assert fonts.choose(_ref("Roboto_Default.ffd", "Roboto")).is_real
    medium = fonts.choose(_ref("Roboto_Medium_Default.ffd", "Roboto Medium"))
    assert (medium.family, medium.weight, medium.is_real) == ("Roboto Test Face", 500, False)
    arial = fonts.choose(_ref("Arial_Default.ffd", "Arial"))
    assert (arial.family, arial.is_real) == ("Arial", False) and fonts.choose(None).family == "Arial"
    notes = fonts.notes()
    assert any("Roboto Medium" in n for n in notes) and any("Arial" in n for n in notes)


def test_without_the_truetype_files_every_roboto_reference_stands_in_and_the_install_is_blamed():
    fonts = fonts2205.CFonts2205(_roboto_install(ttf=False))
    assert not fonts.choose(_ref("Roboto_Default.ffd", "Roboto")).is_real
    assert any("roboto-regular.ttf" in n for n in fonts.notes())


def test_the_preview_counts_its_texts_by_what_they_were_drawn_with():
    movie = feuread.read(_empty_movie())
    fonts = fonts2205.CFonts2205(_roboto_install())
    plain = uirender.CRenderer(movie)
    assert plain.text_font(_ref("Roboto_Default.ffd", "Roboto"), 12).family() == "Roboto"  # the name only
    game = uirender.CRenderer(movie, None, fonts.choose)
    font = game.text_font(_ref("Roboto_Light_Default.ffd", "Roboto Light"), 12)
    game.text_font(_ref("Arial_Default.ffd", "Arial"), 12)
    assert font.family() == "Roboto Test Face" and font.weight() == 300 and font.pixelSize() == 12
    assert (game.m_texts_in_game_font, game.m_texts_in_stand_in) == (1, 1)


def _empty_movie() -> bytes:
    from annotoolbox.formats import feuwrite
    from annotoolbox.formats.feuwrite import encode_rect

    frame = encode_rect((0, 400, 0, 200)) + struct.pack("<HH", 30 << 8, 1)
    end = [feuread.STag(feuread.SHOW_FRAME, b""), feuread.STag(feuread.END, b"")]
    return feuwrite.write(feuread.SMovie(feuread.SIGNATURE, 12, frame, end))


def _chain_styles(language: str) -> list[fontchain.SStyleFaces]:
    return [
        fontchain.SStyleFaces("Body", ("data/fonts/body.otf",), 30, "k-body"),
        fontchain.SStyleFaces("Head", ("data/fonts/head.otf",), 5, "k-head"),
    ]


def test_the_texts_app_shows_a_text_in_the_game_font_of_its_style_and_says_why_it_cannot():
    tree = FakeGameFiles({"data/fonts/head.otf": make_ttf("Head Face"), "data/fonts/body.otf": make_ttf("Body Face")})
    check = fontcover.CFontCheck(tree, "anno117", FakeFontChain(_chain_styles))
    faces = textfont.CFaces(tree, check, "anno117")
    assert faces.family("german")[0] == "Body Face"  # the most used style
    assert faces.family("german", "k-head") == ("Head Face", "")
    assert faces.family("german", "*")[0] == "Body Face"
    assert faces.family("german", "", ("k-head",))[0] == "Head Face"  # the style of the labels that show the text
    lost = textfont.CFaces(
        FakeGameFiles({}), fontcover.CFontCheck(FakeGameFiles({}), "anno117", FakeFontChain(_chain_styles)), "anno117"
    ).family("german")
    assert lost[0] is None and lost[1]  # nothing of the styles is there: the plain font, with a reason


def test_a_game_without_text_styles_shows_its_default_font():
    tree = FakeGameFiles({"data/loca/eng/fonts/georgia.ttf": make_ttf("Georgia Test Face")})
    faces = textfont.CFaces(tree, fontcover.CFontCheck(tree, "anno1404"), "anno1404")
    assert faces.family("english") == ("Georgia Test Face", "")
    tree.glob = None  # the file was looked up once: a row shown later does not search the game's files again
    assert faces.family("english") == ("Georgia Test Face", "")
    tree = FakeGameFiles({"data/loca/eng/fonts/georgia.ttf": make_ttf("Georgia Test Face")})
    other = textfont.CFaces(tree, fontcover.CFontCheck(tree, "anno2070"), "anno2070").family("english")
    assert other[0] is None and other[1]  # no DejaVu there: the plain font, with the reason


def test_the_detail_panel_sets_the_game_font_on_both_boxes_and_the_reason_when_there_is_none():
    from annotoolbox.textedit.detailpanel import CDetailPanel, SActions, SRowView

    nothing = SActions(lambda _t: None, lambda: None, lambda: None, lambda _w: None)
    panel = CDetailPanel(nothing)
    plain = panel.m_target_box.font().family()
    family = gamefonts.load(make_ttf("Panel Face"))
    panel.show_row(SRowView(key="1", source="A", target="A", face=lambda style: (family, "")))
    assert panel.m_source_box.font().family() == panel.m_target_box.font().family() == "Panel Face"
    panel.show_row(SRowView(key="1", source="A", target="A", face=lambda style: (None, "no such font")))
    assert panel.m_target_box.font().family() == plain and panel.m_target_box.toolTip() == "no such font"


LOCA_1404 = "<Localisation><GameFont><FontFilename>fonts/GEORGIA.ttf</FontFilename></GameFont>{fonts}</Localisation>"
FONT_1404 = (
    "<Font><Name>Default</Name><RelativeFontSize>18</RelativeFontSize><Weight>700</Weight>"
    "<FontName>Times New Roman</FontName></Font>"
)
FONT_1701 = (
    "<Font><Name>ToolTip</Name><Name_1024>Arial</Name_1024><Height_1024>16</Height_1024><Weight_1024>0</Weight_1024>"
    "<Name_768>Arial</Name_768></Font><Font><Name>Console</Name><FontSize>14</FontSize><FontName>Courier New</FontName></Font>"
)


def test_the_font_tables_of_1404_and_1701_are_read_from_their_localisation_files_even_when_not_well_formed():
    files = {
        "data/loca/eng/localisation.xml": LOCA_1404.format(fonts=FONT_1404).encode(),
        "data/loca/ger/localisation.xml": b"<x/>",
    }
    assert fontsloca.read(files, files.__getitem__) == [("Default", "Times New Roman", 18.0, 700)]
    broken = {"data/loca/eng/txt/localisation.xml": ("<a>" + FONT_1701 + "<unclosed>").encode()}
    assert fontsloca.read(broken, broken.__getitem__) == [
        ("ToolTip", "Arial", 16.0, 400),
        ("Console", "Courier New", 14.0, 400),
    ]
    assert fontsloca.read({"data/other.xml": b""}, {}.__getitem__) == []


@pytest.mark.skipif(not os.environ.get("ANNO2205_DIR"), reason="needs an installed Anno 2205 (ANNO2205_DIR)")
def test_the_installed_2205_descriptors_read_and_its_roboto_references_draw_in_the_shipped_files():
    from pathlib import Path

    from annotoolbox.othergames import installs, ui2205

    ui = ui2205.CUiFiles(installs.GAMES["anno2205"].tree(Path(os.environ["ANNO2205_DIR"])))
    read = {path: ffdread.read(ui.file(path)) for path in ui.paths(".ffd")}
    assert len(read) == 7 and all(d.kerning_count == 0 and d.version == 9 for d in read.values())
    light = read["data/ui/roboto_light_default.ffd"]
    assert (light.family, light.size, light.distance_field, light.advance("A"), light.advance("m")) == (
        "Roboto Light", 9600, 1, 12800, 18160
    )  # fmt: skip
    bold = read["data/ui/roboto_bold_default.ffd"]  # the placeholder: a font tag with three glyphs, bold bit set
    assert (bold.size, bold.distance_field, bold.bold, sum(g.advance is not None for g in bold.glyphs)) == (
        320,
        0,
        True,
        3,
    )
    fonts = fonts2205.CFonts2205(ui)
    assert fonts.choose(_ref("Roboto_Light_Default.ffd", "Roboto Light")).is_real
    assert not fonts.choose(_ref("Roboto_Thin_Default.ffd", "Roboto Thin")).is_real
