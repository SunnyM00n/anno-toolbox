"""The per-frame size scripts of 2070's dialogs read as data (sizerules2070) and applied by the placing."""

from __future__ import annotations

from pathlib import Path

from annotoolbox.guiold import files, scene, sizerules2070
from annotoolbox.guiold.gui2070 import SEvent
from annotoolbox.sources import gametree

GUI = "data/config/gui/"
LUA = """
-- sets the extent of each object menu top layout
function AdjustBackgroundHeadSize(parentWnd)
	local leftWnd = parentWnd:GetWindow("HEAD_LEFT");
	local rightWnd = parentWnd:GetWindow("HEAD_RIGHT");
	local nameWnd = parentWnd:GetWindow("../NAME");

	leftWnd.Width = parentWnd.Width - rightWnd.Width;
	nameWnd.Width = leftWnd.Width - nameWnd.Left - 30;
end

function UpdateEffectBarPosition(targetWnd)
	if (not targetWnd:IsHiding(true)) then
		targetWnd.Top = 0;
	end
end
"""


def test_a_function_of_extent_assignments_is_read_with_its_windows_as_paths():
    functions = sizerules2070.read_functions(LUA)
    first, second = functions.known["AdjustBackgroundHeadSize"].assigns
    assert (first.target, first.prop) == ("HEAD_LEFT", "Width")
    assert first.terms == (
        (1, sizerules2070.SOperand("", "Width")),
        (-1, sizerules2070.SOperand("HEAD_RIGHT", "Width")),
    )
    assert (second.target, second.prop) == ("../NAME", "Width")
    assert second.terms == (
        (1, sizerules2070.SOperand("HEAD_LEFT", "Width")),
        (-1, sizerules2070.SOperand("../NAME", "Left")),
        (-1, 30.0),
    )


def test_a_function_that_does_anything_else_is_listed_unread_and_never_applied():
    functions = sizerules2070.read_functions(LUA)
    assert functions.unread == ["UpdateEffectBarPosition"] and "UpdateEffectBarPosition" not in functions.known
    product = sizerules2070.read_functions("function F(w)\n\tw.Width = w.Width * 2;\nend\n")
    assert product.unread == ["F"]
    unknown = sizerules2070.read_functions("function F(w)\n\tother.Width = w.Width;\nend\n")
    assert unknown.unread == ["F"]


def test_a_tick_or_show_script_calling_a_read_function_gives_its_assignments_in_order():
    functions = sizerules2070.read_functions(LUA)
    events = [
        SEvent("Tick", "t", "AdjustBackgroundHeadSize(arg.Sender);"),
        SEvent("Show", "s", "-- again\nAdjustBackgroundHeadSize(arg.Sender)"),
        SEvent("Click", "c", "AdjustBackgroundHeadSize(arg.Sender);"),  # not a per-frame event
        SEvent("Tick", "u", "UpdateEffectBarPosition(arg.Sender);"),  # not read
        SEvent("Tick", "v", "Other(arg.Sender);"),
        SEvent("Tick", "w", None),
    ]
    assert sizerules2070.rules_of(events, functions) == [*functions.known["AdjustBackgroundHeadSize"].assigns] * 2


TEXT_BAR = """local panel = arg.Sender:GetWindow("..");
local right = panel:GetWindow("RIGHT");
right.Position = Point(arg.Sender.Size.X, 0);
right.Size = Size(panel.Size.X - arg.Sender.Size.X, right.Size.Y);
"""


def test_an_extent_changed_script_of_positions_and_sizes_is_read_in_its_own_statements():
    events = [SEvent("ExtentChanged", "l", TEXT_BAR), SEvent("Tick", "t", TEXT_BAR)]
    rules = sizerules2070.rules_of(events, sizerules2070.SFunctions(), sizerules2070.ON_CHANGE)
    assert [(rule.target, rule.prop) for rule in rules] == [
        ("../RIGHT", "Left"),
        ("../RIGHT", "Top"),
        ("../RIGHT", "Width"),
        ("../RIGHT", "Height"),
    ]
    assert rules[0].terms == ((1, sizerules2070.SOperand("", "Width")),)
    assert rules[2].terms == ((1, sizerules2070.SOperand("..", "Width")), (-1, sizerules2070.SOperand("", "Width")))
    assert rules[3].terms == ((1, sizerules2070.SOperand("../RIGHT", "Height")),)
    assert sizerules2070.rules_of(events[1:], sizerules2070.SFunctions(), sizerules2070.ON_CHANGE) == []
    other = SEvent("ExtentChanged", "x", "local p = arg.Sender:GetWindow('..'); p.Width = p.Width * 2;")
    assert sizerules2070.rules_of([other], sizerules2070.SFunctions(), sizerules2070.ON_CHANGE) == []


def test_a_script_may_copy_a_whole_extent_onto_a_window_it_looks_up_in_place():
    script = 'arg.Sender:GetWindow("../NAME_LABEL").Extent = arg.Sender.Extent;'
    rules = sizerules2070.rules_of(
        [SEvent("ExtentChanged", "n", script)], sizerules2070.SFunctions(), sizerules2070.ON_CHANGE
    )
    assert [(rule.target, rule.prop, rule.terms) for rule in rules] == [
        ("../NAME_LABEL", prop, ((1, sizerules2070.SOperand("", prop)),)) for prop in sizerules2070.PROPS
    ]


def test_a_text_bars_line_follows_the_end_of_its_text_tag(tmp_path):
    changed = f"<EVENTLIST><EVENT><TYPE>ExtentChanged</TYPE><SLOT>Left_ExtentChanged</SLOT><SCRIPT>{TEXT_BAR}</SCRIPT></EVENT></EVENTLIST>"
    bar = _widget(
        "PANEL",
        "BAR",
        (0, 0, 300, 20),
        _widget("PANEL", "RIGHT", (173, 0, 221, 20)) + _widget("PANEL", "LEFT", (0, 0, 76, 20), "", changed),
    )
    nodes = _nodes(
        tmp_path, f"<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>{bar}</FRAME>"
    )
    assert nodes["RIGHT"].local == (76.0, 0.0, 224.0, 20.0)  # at the tag's end, the rest of the bar wide


LEFT_BAR = """local width = arg.Sender.Parent.Size.X;
local borders = arg.Sender.Size.X;
local middle = arg.Sender:GetWindow("../MIDDLE");
middle.Size = Size(width-borders, middle.Size.Y);
local titlebar = arg.Sender:GetWindow("../../TITLEBAR");
titlebar.Position = Point(arg.Sender.Size.X-20, titlebar.Position.Y);
"""


def test_a_script_with_numeric_locals_and_a_parent_is_read_with_them_spliced_in():
    rules = sizerules2070.rules_of(
        [SEvent("ExtentChanged", "l", LEFT_BAR)], sizerules2070.SFunctions(), sizerules2070.ON_CHANGE
    )
    by = {(rule.target, rule.prop): rule.terms for rule in rules}
    assert by[("../MIDDLE", "Width")] == (
        (1, sizerules2070.SOperand("..", "Width")),
        (-1, sizerules2070.SOperand("", "Width")),
    )
    assert by[("../../TITLEBAR", "Left")] == ((1, sizerules2070.SOperand("", "Width")), (-1, 20.0))
    assert by[("../../TITLEBAR", "Top")] == ((1, sizerules2070.SOperand("../../TITLEBAR", "Top")),)


def test_a_widget_whose_mouse_exit_scales_it_down_rests_scaled_down(tmp_path):
    leave = "<SCRIPT>if (not arg.Sender.Toggled) then MainMenuUtils.ButtonScaleDown(arg.Sender); end</SCRIPT>"
    events = f"<EVENTLIST><EVENT><TYPE>MouseExit</TYPE><SLOT>b_exit</SLOT>{leave}</EVENT></EVENTLIST>"
    body = _widget("BUTTON", "B", (0, 0, 40, 40), "", events) + _widget("BUTTON", "STILL", (50, 0, 40, 40))
    nodes = _nodes(
        tmp_path, f"<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>{body}</FRAME>"
    )
    assert nodes["B"].props["SCALEX"] == "0.8" and nodes["B"].props["SCALEY"] == "0.8"
    assert "SCALEX" not in nodes["STILL"].props


def _game(tmp_path: Path, body: str, lua: str | None = LUA) -> files.COldGui:
    game = tmp_path / "game"
    for name, text in {GUI + "menudefinitions/one.dlg": body, "data/scripts/fastgui.lua": lua}.items():
        if text is not None:
            path = game / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    return files.COldGui(gametree.loose_tree(game))


def _widget(kind: str, name: str, extent: tuple, inside: str = "", props: str = "") -> str:
    left, top, width, height = extent
    return (
        f"<{kind}><PATHID>{name}</PATHID><EXTENT><LEFT>{left}</LEFT><TOP>{top}</TOP><WIDTH>{width}</WIDTH>"
        f"<HEIGHT>{height}</HEIGHT></EXTENT>{props}{inside}</{kind}>"
    )


TICK = "<EVENTLIST><EVENT><TYPE>Tick</TYPE><SLOT>BackgroundHead_Tick</SLOT><SCRIPT>{}</SCRIPT></EVENT></EVENTLIST>"


def _menu(call: str = "AdjustBackgroundHeadSize(arg.Sender);") -> str:
    head = _widget(
        "BOXLAYOUT",
        "BACKGROUND_HEAD",
        (0, 0, 361, 50),
        _widget("PANEL", "HEAD_LEFT", (0, 0, 54, 50)) + _widget("PANEL", "HEAD_RIGHT", (210, 0, 151, 50)),
        "<XSPACE>0</XSPACE><LEFT_TO_RIGHT>1</LEFT_TO_RIGHT>" + TICK.format(call),
    )
    body = head + _widget("LABEL", "NAME", (46, 13, 100, 30))
    return f"<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>{body}</FRAME>"


def _nodes(tmp_path: Path, menu: str, lua: str | None = LUA) -> dict[str, scene.SNode]:
    old = _game(tmp_path, menu, lua)
    root = scene.build(old, old.dialog(GUI + "menudefinitions/one.dlg"))
    return {node.name: node for node in root.walk()}


def test_the_head_script_makes_the_right_piece_stand_at_the_heads_width_less_its_own(tmp_path):
    nodes = _nodes(tmp_path, _menu())
    assert nodes["HEAD_LEFT"].local[2] == 361 - 151  # the box stacks the right piece after it, at x = 210
    assert nodes["HEAD_RIGHT"].local[:3] == (361 - 151, 0.0, 151.0)
    assert (
        nodes["NAME"].local[2] == 361 - 151 - 46 - 30
    )  # the sibling "../NAME" takes the left piece's width less its left


def test_the_right_piece_may_have_another_width_than_the_one_stored(tmp_path):
    narrow = _menu().replace("<WIDTH>151</WIDTH>", "<WIDTH>50</WIDTH>")
    nodes = _nodes(tmp_path, narrow)
    assert nodes["HEAD_LEFT"].local[2] == 361 - 50 and nodes["HEAD_RIGHT"].local[0] == 361 - 50


def test_without_the_script_or_its_file_the_box_stacks_the_stored_widths(tmp_path):
    for index, (menu, lua) in enumerate(((_menu("Other(arg.Sender);"), LUA), (_menu(), None), (_menu(), "-- none"))):
        nodes = _nodes(tmp_path / str(index), menu, lua)
        assert nodes["HEAD_LEFT"].local[2] == 54 and nodes["HEAD_RIGHT"].local[0] == 54
        assert nodes["NAME"].local[2] == 100


def test_an_assignment_naming_a_window_the_dialog_lacks_is_skipped(tmp_path):
    lua = LUA.replace('"../NAME"', '"../GONE"')
    nodes = _nodes(tmp_path, _menu(), lua)
    assert nodes["HEAD_LEFT"].local[2] == 361 - 151 and nodes["NAME"].local[2] == 100


def test_a_row_calling_the_even_sizing_script_shares_its_width_among_the_visible_children(tmp_path):
    changed = "<EVENTLIST><EVENT><TYPE>ExtentChanged</TYPE><SLOT>t</SLOT><SCRIPT>MainMenuUtils.MakeChildrenEvenSized(arg.Sender)</SCRIPT></EVENT></EVENTLIST>"
    tabs = "".join(_widget("BUTTON", name, (0, 0, 246, 32)) for name in ("A", "B", "C"))
    tabs += _widget("BUTTON", "GONE", (0, 0, 246, 32), "", "<VISIBLE>0</VISIBLE>")
    columns = "<LINE_ORDER>0</LINE_ORDER><LINECOLUMNCOUNT>9</LINECOLUMNCOUNT><XSPACE>0</XSPACE>"
    row = _widget("BOXLAYOUT", "TABS", (0, 0, 600, 32), tabs, columns + changed)
    nodes = _nodes(
        tmp_path, f"<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>600</WIDTH><HEIGHT>300</HEIGHT></EXTENT>{row}</FRAME>"
    )
    assert [(nodes[name].local[0], nodes[name].local[2]) for name in "ABC"] == [(0, 200), (200, 200), (400, 198)]
    assert nodes["GONE"].local[2] == 246


def test_a_centred_frame_that_takes_its_contents_size_is_centred_again(tmp_path):
    frame = (
        "<FRAME><PATHID>F</PATHID><EXTENT><TOP>40</TOP><WIDTH>1280</WIDTH><HEIGHT>200</HEIGHT></EXTENT>"
        "<AUTOSIZE>1</AUTOSIZE><LAYOUTMODEH>3</LAYOUTMODEH>"
        + _widget("LABEL", "TITLE", (300, 20, 600, 28))
        + _widget("PANEL", "STRIP", (0, 0, 1600, 200), "", "<LAYOUTMODEH>3</LAYOUTMODEH>")
        + "</FRAME>"
    )
    nodes = _nodes(tmp_path, frame)
    middle = scene.REFERENCE_SIZE[0] / 2
    assert nodes["F"].rect[2] == 900 and nodes["F"].rect[0] == middle - 450
    assert nodes["STRIP"].rect[0] == middle - 800  # against the frame's final width
