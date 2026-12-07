"""2070's UI files (gui2070): widgets, templates, backgrounds, support files."""

import pytest

from annotoolbox.guiold import gui2070

DLG = """<FRAME><PATHID>home</PATHID><UNIQUEID>7</UNIQUEID><TEMPLATE_REF_ID>FRAME_TPL</TEMPLATE_REF_ID>
<EXTENT><LEFT>0</LEFT><TOP>485</TOP><WIDTH>477</WIDTH><HEIGHT>538</HEIGHT></EXTENT>
<BUTTON><PATHID>quit</PATHID><UNIQUEID>12</UNIQUEID><TEMPLATE_REF_ID>BTN</TEMPLATE_REF_ID>
<TEXTGUID>1234</TEXTGUID><EVENTLIST><EVENT><TYPE>Click</TYPE><SLOT>Todesktop_Click</SLOT></EVENT>
<EVENT><TYPE>MouseEnter</TYPE><SLOT>x</SLOT><SCRIPT>MainMenuUtils.CheckBoxMouseEnter()</SCRIPT></EVENT></EVENTLIST>
</BUTTON></FRAME>"""
TPL_BTN = "<TEMPLATE><PATHID>BTN</PATHID><TEMPLATE_REF_ID>BASE</TEMPLATE_REF_ID><EXTENT><WIDTH>352</WIDTH><HEIGHT>56</HEIGHT></EXTENT></TEMPLATE>"
TPL_BASE = "<TEMPLATE><PATHID>BASE</PATHID><EXTENT><WIDTH>10</WIDTH><HEIGHT>10</HEIGHT><LEFT>3</LEFT></EXTENT><FONT>StartScreen</FONT></TEMPLATE>"
BKG = """<BackgroundLayout><m_localIconFileMap><i>data/graphics/ui/a.png</i></m_localIconFileMap><BackgroundInfo><i>
<LayoutName>Normal</LayoutName><m_XSize>3</m_XSize><m_YSize>1</m_YSize>
<m_Color_H>0</m_Color_H><m_Color_S>1</m_Color_S><m_Color_V>1</m_Color_V><m_Color_A>1</m_Color_A>
<IconList><i><LocalFileID>0</LocalFileID><tileX>0</tileX><tileY>0</tileY><tileWidth>8</tileWidth><tileHeight>32</tileHeight>
<flags>0</flags><Width>8</Width><Height>32</Height></i><i><LocalFileID>0</LocalFileID><tileX>8</tileX><tileY>0</tileY>
<tileWidth>4</tileWidth><tileHeight>32</tileHeight><flags>4</flags><Width>4</Width><Height>32</Height></i></IconList>
</i></BackgroundInfo></BackgroundLayout>"""


def test_dialog_widgets_events_and_templates():
    home = gui2070.parse_widget_file(DLG)
    quit_ = home.children[0]
    assert home.cls == "CGUIWndFrame" and quit_.kind == "BUTTON" and quit_.uid == 12
    assert gui2070.extent(home.props) == (0, 485, 477, 538)
    assert [(e.slot, e.script) for e in quit_.events] == [
        ("Todesktop_Click", None),  # the dialog's own code
        ("x", "MainMenuUtils.CheckBoxMouseEnter()"),  # Lua
    ]
    templates = gui2070.CTemplates([gui2070.parse_widget_file(TPL_BTN), gui2070.parse_widget_file(TPL_BASE)])
    eff = templates.effective(quit_)
    assert eff["EXTENT"] == {"WIDTH": "352", "HEIGHT": "56", "LEFT": "3"} and eff["FONT"] == "StartScreen"
    assert templates.missing(home.templates) == ["FRAME_TPL"]


def test_backgrounds_are_nine_slices():
    bkg = gui2070.parse_background(BKG)
    normal = bkg.states["Normal"]
    assert bkg.files == ["data/graphics/ui/a.png"] and normal.grid == (3, 1)
    assert [t.flags & gui2070.TILE_STRETCH_X for t in normal.tiles] == [0, 4]  # the middle stretches


def test_support_files():
    assert gui2070.tooltip_text_id("TOOLTIP_DISABLED", 1234) == 20_001_234
    assert gui2070.parse_color("HSV;210;20;92") == ("HSV", (210.0, 20.0, 92.0)) and gui2070.parse_color("255") == 255
    assert gui2070.parse_css("/* c */ p, h1 { color: red; font-size: 12 }") == [
        (["p", "h1"], {"color": "red", "font-size": "12"})
    ]
    assert gui2070.parse_layout_names("Button-Layouts:\n*Normal\nNormal+MouseOver\n") == {
        "Button": [("Normal", True), ("Normal+MouseOver", False)]
    }
    assert gui2070.read_gui_file("x/y.bkg.png", b"\xee\xee\xff\xff") is None  # a 4-byte preview stub


@pytest.mark.parametrize(
    "read",
    [
        gui2070.parse_widget_file,
        gui2070.parse_background,
        gui2070.parse_text_colors,
        gui2070.parse_sequence,
        gui2070.parse_editor_schema,
        gui2070.parse_xml,
    ],
)
@pytest.mark.parametrize("data", [b"", DLG.encode()[:60], b"GOLD\0 not XML"], ids=["empty", "truncated", "not XML"])
def test_a_damaged_xml_file_raises_the_readers_own_error(read, data):
    with pytest.raises(gui2070.CGuiFileError):
        read(data)


@pytest.mark.parametrize(
    ("path", "data"),
    [
        ("a/x.dlg", DLG.replace("<UNIQUEID>7<", "<UNIQUEID>seven<").encode()),
        ("a/x.bkg", BKG.replace("<m_XSize>3<", "<m_XSize>three<").encode()),
        ("a/x.png", b"\x89PNG\r\n\x1a\n"),  # cut after the magic
        ("a/x.cgt", "G".encode("utf-16-le") + b"\0\0M\x05"),  # cut inside a record's count
        ("a/x.cgt", "G".encode("utf-16-le") + b"\0\0M\x05\x00"),  # cut before its entries
        ("a/path.map", b"\x01"),
        ("a/x.css", b"p { color: red"),
        ("a/x.tcd", b"<p>"),
        ("a/x.unknown", b""),
    ],
)
def test_a_damaged_file_of_any_kind_raises_the_readers_own_error(path, data):
    with pytest.raises(gui2070.CGuiFileError):
        gui2070.read_gui_file(path, data)


SEQUENCE = (
    "<sequence><duration>500</duration><blocking>1</blocking><track>"
    "<keyframe><properties><time>0</time><Left><valuetype>0</valuetype><valueoffset>1024</valueoffset></Left>"
    "</properties><interpolation/></keyframe>"
    "<keyframe><properties><time>0.5</time><Left><valuetype>0</valuetype><valueoffset>0</valueoffset></Left>"
    "</properties><interpolation><Left><valueoffset><inX>-0.4</inX><inY>-0.2</inY><outX>0.4</outX><outY>0</outY>"
    "</valueoffset></Left></interpolation></keyframe></track>"
    "<marker><name>Show</name><time>0</time><soundGUID>0</soundGUID><loop>1</loop></marker>"
    "<marker><name>BeforeHide</name><time>0.5</time><soundGUID>0</soundGUID><loop>0</loop></marker></sequence>"
)


def test_a_sequence_keeps_its_markers_and_its_keys_bezier_handles():
    sequence = gui2070.parse_sequence(SEQUENCE)
    assert sequence.markers == [gui2070.SMarker("Show", 0.0, True), gui2070.SMarker("BeforeHide", 0.5, False)]
    assert sequence.handles == [[{}, {"Left": (-0.4, -0.2, 0.4, 0.0)}]]  # a key without handles is linear
    assert sequence.tracks[0][1][1]["Left"] == {"valuetype": "0", "valueoffset": "0"}
    with pytest.raises(gui2070.CGuiFileError):
        gui2070.parse_sequence(SEQUENCE.replace("<time>0.5</time><soundGUID>", "<time>half</time><soundGUID>"))


def test_a_truncated_table_file_is_refused_instead_of_looping():
    header = "GOLD".encode("utf-16-le")
    with pytest.raises(ValueError, match="unterminated"):
        gui2070.parse_cgt(header)  # no terminator after the header
    with pytest.raises(ValueError, match="unterminated"):
        gui2070.parse_cgt(header + b"\0\0" + b"M\x01\x00S" + "ab".encode("utf-16-le"))  # a string that never ends
    assert gui2070.parse_cgt(header + b"\0\0").records == []


def test_an_empty_nested_property_in_a_template_adds_no_field_over_the_ones_below():
    """``VALUE_LABEL_TEMPLATE`` writes an empty ``TEXTSETTING``: the default template's alignment must stay."""
    base = gui2070.parse_widget_file(
        "<TEMPLATE><PATHID>BASE</PATHID><TEXTSETTING><ALIGNMENT_HORIZONTAL>1</ALIGNMENT_HORIZONTAL></TEXTSETTING>"
        "<FONT>A</FONT></TEMPLATE>"
    )
    empty = gui2070.parse_widget_file(
        "<TEMPLATE><PATHID>EMPTY</PATHID><TEMPLATE_REF_ID>BASE</TEMPLATE_REF_ID><TEXTSETTING></TEXTSETTING>"
        "<FONT></FONT></TEMPLATE>"
    )
    label = gui2070.parse_widget_file("<LABEL><TEMPLATE_REF_ID>EMPTY</TEMPLATE_REF_ID></LABEL>")
    props = gui2070.CTemplates([base, empty]).effective(label)
    assert props["TEXTSETTING"] == {"ALIGNMENT_HORIZONTAL": "1"} and props["FONT"] == ""  # a plain value is replaced


def test_a_0_or_1_property_is_on_for_1_alone_and_takes_its_default_without_a_value():
    props = {"ON": "1", "SPACED": " 1 ", "OFF": "0", "EMPTY": "", "OTHER": "true"}
    assert [gui2070.is_on(props, key) for key in props] == [True, True, False, False, False]
    assert gui2070.is_on(props, "EMPTY", True) and gui2070.is_on(props, "MISSING", True)
    assert not gui2070.is_on(props, "OFF", True) and not gui2070.is_on(props, "MISSING")
    assert gui2070.text_setting({"TEXTSETTING": {"FONT": "A"}}) == {"FONT": "A"}
    assert gui2070.text_setting({"TEXTSETTING": ""}) == {} == gui2070.text_setting({})
