"""A label's text as 2070's program lays it out (guiold/labeltext): its ``TEXTSETTING`` as the text box's style, on
the synthetic font (``Body``: a cell and a line of 20, ``H`` and ``O`` 13 wide, a full stop 10)."""

from __future__ import annotations

from tests.guiold.guioldfakes import font_install

from annotoolbox.guiold import labeltext, placing, richtext, scene
from annotoolbox.guiold.fontfaces import COldMetrics
from annotoolbox.guiold.labeltext import CLabelText, SLabelFont, SLabelSetting

SHEET = """.mid { vertical-align: middle; } .big { font-size: 30px; color: #ff0000; gradient-color: #0000ff; }
.end { text-align: right; } b { font-weight: bolder; }"""  # the last as html4.css has it


def _labels(tmp_path) -> tuple[CLabelText, SLabelFont]:
    old = font_install(tmp_path, SHEET)
    return CLabelText(COldMetrics(old), old.sheet), SLabelFont(old.fonts["Body"], (1, 2, 3))


def _runs(laid) -> list[tuple[float, float, str]]:
    return [(item.matrix[4], item.matrix[5], item.text) for item in laid.items if item.kind == "text"]


def test_the_settings_are_read_from_the_text_setting_else_the_widget():
    props = {"TEXTSETTING": {"ALIGNMENT_HORIZONTAL": "2", "ENABLE_DOTS": "1"}, "ALIGNMENT_VERTICAL": "1",
             "ENABLE_LINEBREAK": "1", "RESIZEPARENTWINDOW": "3"}  # fmt: skip
    assert labeltext.setting_of(props) == SLabelSetting(2, 1, True, True, 3)
    assert labeltext.setting_of({}) == SLabelSetting()


def test_the_text_stands_at_the_top_middle_or_bottom_of_its_box_and_a_taller_one_at_the_top(tmp_path):
    labels, look = _labels(tmp_path)
    tops = [_runs(labels.lay("HO", look, SLabelSetting(vertical=v), (100.0, 50.0)))[0][1] for v in (0, 1, 2)]
    assert tops == [0.0, 15.0, 30.0]
    by_class = labels.lay("HO", SLabelFont(look.font, None, "mid"), SLabelSetting(vertical=3), (100.0, 50.0))
    assert _runs(by_class)[0][1] == 15.0  # 3: the class's own
    assert _runs(labels.lay("HO", look, SLabelSetting(vertical=2), (100.0, 0.0)))[0][1] == 0.0  # no room: the top


def test_the_text_is_left_centred_right_justified_or_as_its_class_says(tmp_path):
    labels, look = _labels(tmp_path)
    lefts = [_runs(labels.lay("HO", look, SLabelSetting(horizontal=h), (100.0, 20.0)))[0][0] for h in (0, 1, 2)]
    assert lefts == [0.0, 37.0, 74.0]
    justified = labels.lay("HO HO HO", look, SLabelSetting(horizontal=3, is_wrapping=True), (70.0, 40.0))
    assert _runs(justified) == [(0.0, 0.0, "HO"), (44.0, 0.0, "HO"), (0.0, 20.0, "HO")]
    by_class = labels.lay("HO", SLabelFont(look.font, None, "end"), SLabelSetting(horizontal=4), (100.0, 20.0))
    assert _runs(by_class)[0][0] == 74.0  # 4: the class's own


def test_without_a_line_break_the_text_stays_on_one_line_and_dots_cut_it(tmp_path):
    labels, look = _labels(tmp_path)
    assert _runs(labels.lay("HO HO", look, SLabelSetting(), (30.0, 20.0))) == [(0.0, 0.0, "HO HO")]
    assert _runs(labels.lay("HOHOHOHO", look, SLabelSetting(has_dots=True), (60.0, 20.0))) == [(0.0, 0.0, "HO...")]


def test_dots_with_a_line_break_keep_the_lines_that_fit_and_end_the_last_with_dots(tmp_path):
    labels, look = _labels(tmp_path)
    laid = labels.lay("HO HO HO", look, SLabelSetting(has_dots=True, is_wrapping=True), (60.0, 45.0))
    assert _runs(laid) == [(0.0, 0.0, "HO"), (0.0, 20.0, "HO...")]
    assert _runs(labels.lay("HO HO", look, SLabelSetting(has_dots=True, is_wrapping=True), (60.0, 45.0)))[-1][2] == "HO"


def test_the_class_wraps_the_text_its_color_size_and_gradient_over_the_labels(tmp_path):
    labels, look = _labels(tmp_path)
    item = labels.lay("H", SLabelFont(look.font, (1, 2, 3), "big"), SLabelSetting(), (100.0, 40.0)).items[0]
    assert (item.color, item.style.size, item.effects) == ((255, 0, 0), 30.0, {"gradient": {"color": (0, 0, 255)}})
    plain = labels.lay("<b>H</b>O", look, SLabelSetting(), (100.0, 40.0))
    assert [(item.text, item.style.is_bold, item.size[0]) for item in plain.items] == [
        ("H", True, 14.0),
        ("O", False, 13.0),
    ]
    assert plain.items[1].color == (1, 2, 3)  # the label's colour without a class


def test_the_measure_wraps_at_the_width_asked_in_the_class_given(tmp_path):
    labels, look = _labels(tmp_path)
    assert labels.measure("HO HO", look.font, 0.0) == (65.0, 20.0)
    assert labels.measure("HO HO", look.font, 30.0) == (26.0, 40.0)
    big = richtext.CStyleSheet.parse(SHEET).get("big")
    assert labels.measure("H", look.font, 0.0, big)[1] == 30.0  # the class's size
    assert labels.lay("HO", look, SLabelSetting(), (10.0, 10.0)) is labels.lay(
        "HO", look, SLabelSetting(), (10.0, 10.0)
    )


def test_a_resizing_label_wraps_at_its_box_or_its_maximum_and_keeps_its_margins(tmp_path):
    dialog = """<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<LABEL><PATHID>TALL</PATHID><TEXT>HO HO</TEXT><PADDINGLEFT>2</PADDINGLEFT><PADDINGTOP>3</PADDINGTOP>
<TEXTSETTING><FONT>Body</FONT><RESIZEPARENTWINDOW>2</RESIZEPARENTWINDOW><ENABLE_LINEBREAK>1</ENABLE_LINEBREAK>
</TEXTSETTING><EXTENT><WIDTH>32</WIDTH><HEIGHT>5</HEIGHT></EXTENT></LABEL>
<LABEL><PATHID>WIDE</PATHID><TEXT>HO HO</TEXT><MAXSIZE>40; 0</MAXSIZE><TEXTSETTING><FONT>Body</FONT>
<RESIZEPARENTWINDOW>1</RESIZEPARENTWINDOW><ENABLE_LINEBREAK>1</ENABLE_LINEBREAK></TEXTSETTING>
<EXTENT><TOP>100</TOP><WIDTH>10</WIDTH><HEIGHT>5</HEIGHT></EXTENT></LABEL></FRAME>"""
    path = tmp_path / "data/config/gui/menudefinitions/one.dlg"
    path.parent.mkdir(parents=True)
    path.write_text(dialog, encoding="utf-8")
    old = font_install(tmp_path)
    labels = CLabelText(COldMetrics(old), old.sheet)
    built = scene.build(old, old.dialog("data/config/gui/menudefinitions/one.dlg"), measure=labels.measure)
    nodes = {node.name: node for node in built.walk()}
    assert nodes["TALL"].rect[2:] == (32.0, 40.0 + 3.0)  # wrapped in its box (30 inside its padding), its padding kept
    assert placing.wrap_width(nodes["WIDE"], (0, 1)) == 40.0 and nodes["WIDE"].rect[2:] == (26.0, 40.0)
