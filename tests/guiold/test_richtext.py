"""2070's text style sheet and rich text (``richtext``): the browser defaults and the game's sheet, descendant rules,
a label's style class, the icons of a text and the style lengths."""

from __future__ import annotations

from dataclasses import replace

from tests.guiold.guioldfakes import GUI, placed_nodes

from annotoolbox.guiold import fontfaces, richlayout, richmarkup, richstyle, richtext
from annotoolbox.sources import gametree

SHEET = """/* the classes the tests use */ .uppercase { text-transform: uppercase; }
.gradientHeadline { color: #ffffff; gradient-color: #8bb6ff; } tthead { font-size: 26px; font-weight: bold; }
.tooltipicon { width: 32px; height: 32px; } .costs .tooltip-icon { width: 13px; }"""


def test_a_label_takes_its_style_class_and_a_text_its_styles_tables_and_icons(tmp_path):
    nodes = placed_nodes(tmp_path, """<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<LABEL><PATHID>HEAD</PATHID><TEXT>title</TEXT><TEXTSETTING><STYLESELECTOR>uppercase</STYLESELECTOR></TEXTSETTING>
<EXTENT><WIDTH>100</WIDTH><HEIGHT>20</HEIGHT></EXTENT></LABEL>
<LABEL><PATHID>GLOW</PATHID><TEXTSETTING><STYLESELECTOR>gradientHeadline</STYLESELECTOR></TEXTSETTING></LABEL></FRAME>""",
                    {"textstyles.css": SHEET})  # fmt: skip
    assert nodes["HEAD"].text == "TITLE" and nodes["HEAD"].style.is_upper_case
    glow = nodes["GLOW"].style
    assert (glow.color, glow.gradient, glow.selector) == ((255, 255, 255), (0x8B, 0xB6, 0xFF), "gradientheadline")
    sheet = richtext.CStyleSheet.parse(SHEET)
    assert "costs" not in sheet.m_styles and sheet.get("TTHEAD").size == 26.0  # a descendant rule is left out
    assert sheet.get("tooltipicon").width == 32.0
    assert richtext.icon_guids('a <icon guid="7" /> b <ICON guid="8">') == ["7", "8"]


RULES = r"""p { margin-bottom: 4px; }
.x { color: #00ff00; }
.a .b { color: #ff0000; }
.newsbody hr { display: block; height: 1px; background-image: url("data\config\gui\Backgrounds\line.bkg"); }
buffname icon { height: 22px; }
helperquestmailtext b { color: #e0bf22; font-weight: bolder; }
td.cell { width: 100px; }
a:hover { color: #aaaaff; }
.wide { width: 300px; margin-top: 2px; padding-left: 5px; padding-right: 3px;
background-image: url("data\config\gui\Backgrounds\table.bkg"); }
.bar { padding-left: 8px; background-image: url("data\config\gui\Backgrounds\bar.bkg"); }"""


def test_the_sheet_reads_the_browser_defaults_first_and_needs_the_games_own_sheet(tmp_path):
    root = tmp_path / "game"
    (root / GUI).mkdir(parents=True)
    (root / GUI / "html4.css").write_text("p { margin-top: 1px; color: #000000; }", encoding="utf-8")
    assert richtext.CStyleSheet.read(gametree.loose_tree(root)).m_rules == []  # no textstyles.css: no sheet
    (root / GUI / "textstyles.css").write_text("p { color: #ffffff; }", encoding="utf-8")
    sheet = richtext.CStyleSheet.read(gametree.loose_tree(root))
    assert sheet.declarations(("p", ())) == {"margin-top": "1px", "color": "#ffffff"}  # the game's sheet wins


def test_the_sheets_descendant_rules_style_an_element_by_its_ancestors():
    sheet = richtext.CStyleSheet.parse(RULES)
    assert len(sheet.m_rules) == 9  # the state rule is left out
    assert sheet.match(("span", ("b",)), (("x", ("a",)),)).color == (255, 0, 0)  # .a .b: an ancestor with a
    assert sheet.match(("span", ("b",)), ()) is None and sheet.match(("td", ("cell",)), ()).width == 100.0
    merged = sheet.match(("p", ("x", "other")), ())  # p's rule and the class's both apply
    assert merged.color == (0, 255, 0) and merged.margin[2] == 4.0
    assert sheet.match(("hr", ()), (("", ("newsbody",)), ("b", ()))).picture == "data/config/gui/backgrounds/line.bkg"
    assert sheet.declarations(("icon", ()), (("buffname", ()),)) == {"height": "22px"}
    bold = sheet.declarations(("b", ()), (("helperquestmailtext", ()),))
    assert bold == {"color": "#e0bf22", "font-weight": "bolder"} and sheet.declarations(("b", ()), ()) == {}
    text = ('<span class="newsbody">a<hr/>b</span><buffname>z <icon guid="5"/></buffname>'
            '<helperquestmailtext>x <b>y</b></helperquestmailtext><b>n</b><z class="b">c</z>')  # fmt: skip
    assert richtext.box_pictures(text, sheet) == ["data/config/gui/backgrounds/line.bkg"]
    assert richtext.icon_guids(text) == ["5"] and richtext.plain(text) == "abz x ync"


def test_a_long_word_is_broken_and_a_dotted_line_gives_up_whole_words_for_its_dots():
    metrics = fontfaces.COldMetrics(None)
    layout = richlayout.CRichLayout(metrics, richtext.CStyleSheet.parse(""))
    root = richstyle.root_style(metrics, None, (0, 0, 0))
    em = layout.advance("a", root)  # no font: every character as wide

    def texts(text: str, style: richstyle.SComputed, width: float) -> list[str]:
        return [item.text for item in layout.flow(richmarkup.parse(text).children, style, (), width).items]

    assert texts("abcdefg", root, 3.5 * em) == ["abc", "def", "g"]
    dotted = replace(root, overflow="dotted")
    assert texts("abcdefgh", dotted, 6.5 * em) == ["abc..."]
    assert texts("ab cdefgh", dotted, 5.5 * em) == ["ab..."]  # no character of the second word fits: the dots move
    assert texts("abcdefgh", dotted, 2.0 * em) == []  # not even the dots fit


def test_a_stray_dot_in_a_style_length_is_not_a_number():
    assert richtext._px(".") is None and richtext._px("1.5.2px") is None
    assert richtext._px(".5em", 10.0) == 5.0 and richtext._px("12px") == 12.0
    assert richtext._share("..%") is None and richtext._share("50%") == 0.5
