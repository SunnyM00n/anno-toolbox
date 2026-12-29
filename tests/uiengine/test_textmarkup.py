"""A label's markup and text expressions (uiengine/textmarkup), and a picture inside a text placed by the layout as the
widget its tag names (uiengine/labels): the tag library and the widget file are synthetic."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import (
    UIEDIT_VERSIONS,
    arrange_files,
    image_node,
    root_node,
    template_container,
    ui_file_bytes,
)

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.sources import gametree
from annotoolbox.uicore import linebreak, textstyle
from annotoolbox.uiengine import labels, layout, placeholders, textmarkup, textmetrics, uifiles, viewmodels

KEY, LIBRARY = (str(uuid.uuid5(uuid.NAMESPACE_URL, name)) for name in ("textmarkup/key", "textmarkup/library"))
KEY_CAP = '<custom-entity tag="DefaultKey"> <custom-properties KeyText="Shift"/> </custom-entity>'


def test_the_markup_is_read_into_runs_line_breaks_and_pictures():
    markup = textmarkup.parse(
        f"{KEY_CAP} Hold <b>bold <i>both</i></b><br/><font color='#FF8000'>orange</font> "
        "<img src='data/ui/icon.png' width='22' height='24'/>&amp;<sigh></br>end"
    )
    first, second = chr(linebreak.INLINE), chr(linebreak.INLINE + 1)
    assert markup.plain == f"{first} Hold bold both\norange {second}&<sigh>\nend"
    assert markup.inline == (
        textmarkup.SInline("entity", "DefaultKey", (("KeyText", "Shift"),)),
        textmarkup.SInline("img", "data/ui/icon.png", size=(22.0, 24.0)),
    )
    looks = {run.text: (run.is_bold, run.is_italic, run.color) for run in markup.runs}
    assert looks["bold "] == (True, False, None) and looks["both"] == (True, True, None)
    assert looks["orange"] == (False, False, "#FF8000") and looks[" Hold "] == (False, False, None)
    assert [run.inline for run in markup.runs if run.inline >= 0] == [0, 1]
    assert markup.unknown == ("sigh",)  # a tag outside the known set: the game shows it as written
    assert textmarkup.parse("<Pfeift 2205-Thema>").plain == "<Pfeift 2205-Thema>"  # a subtitle the running game showed
    assert textmarkup.parse("no tags").runs == (textmarkup.SRun("no tags"),)


def test_expressions_are_filled_with_their_number_format_and_a_hole_too():
    seen = []

    def resolve(expression: str, number_format: str) -> str:
        seen.append((expression, number_format))
        return "#"

    text = 'a {AssetData(1).Text} b {Time ~Duration} {} {Text:GetText("x}y")} {f({1})} c {open'
    assert textmarkup.evaluate(text, resolve) == "a # b # # # # c {open"
    assert seen == [("AssetData(1).Text", ""), ("Time", "Duration"), ("", ""), ('Text:GetText("x}y")', ""),
                    ("f({1})", "")]  # fmt: skip
    assert textmarkup.evaluate("plain", resolve) == "plain"


def test_a_label_fills_a_line_another_line_names_and_a_placeholder_for_the_rest():
    texts = {5: "five {Text:GetText(6)}", 6: "six"}
    ctx = SimpleNamespace(m_files=SimpleNamespace(texts=lambda language: texts), m_language="english")
    filled = labels.expressions(ctx, "a {Text:GetText(5)} b {Money ~Rounded} {} {Text:GetText(7)}")
    short = placeholders.TEXTS["short"]  # the checks do not judge it
    assert filled == f"a five six b {labels.EXPRESSION_NUMBER} {short} {short}"


def _library() -> dict:
    """The tag library: ``DefaultKey`` places the key cap file."""
    root = phoenixedit.new_object(SCHEMA, "e1523167", guid=uuid.UUID(LIBRARY).bytes_le, is_root=True,
                                  versions=UIEDIT_VERSIONS)  # fmt: skip
    entry = phoenixedit.new_object(SCHEMA, "702da4ea", versions=UIEDIT_VERSIONS)
    fields.set_value(entry, "Tag", "DefaultKey")
    phoenixedit.set_objects(entry, "WidgetInstance", [template_container("KeyImage", KEY)])
    phoenixedit.set_objects(root, "Associations", [entry])
    return root


def _key_cap() -> dict:
    """A key cap file: its picture (64 x 32) and the ``KeyText`` property an entity passes."""
    root = root_node(KEY)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=UIEDIT_VERSIONS)
    wf.add_instance(image_node("Cap"))
    wf.add_property("KeyText", "string", "")
    wf.finish("key")
    return root


def _label(text: str, group: str | None) -> dict:
    node = phoenixedit.new_object(SCHEMA, "41a404e5", guid=uuid.uuid4().bytes_le, versions=UIEDIT_VERSIONS)
    for name, value in (("Text", text), ("Html", True), ("TextPlane", (400.0, 30.0)), ("HorizontalOverflow", 5)):
        fields.set_value(node, name, value)
    if group:
        fields.set_value(node, "LoadableAssetGroup", group)
    return node


def _measure(text, style, width_px):
    lines = textmetrics.lay_out(text, style, width_px, style.plane[1], linebreak.estimate(style.size))
    return lines.width_px, lines.height_px


def _context(tmp_path) -> tuple[layout.CContext, layout.CPlacer]:
    arrange_files(tmp_path, **{KEY: _key_cap()})
    (tmp_path / "game" / phoenix.GENERATED / LIBRARY).write_bytes(ui_file_bytes("LG", _library()))
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    ctx = layout.CContext(files, viewmodels.CSamples(), _measure)
    return ctx, layout.CPlacer(ctx, layout.SFrame((1920.0, 1080.0)))


def test_a_pictures_widget_is_drawn_where_its_line_puts_it(tmp_path):
    ctx, host = _context(tmp_path)
    node = _label(f"ab {KEY_CAP}", LIBRARY)
    text, style, size = labels.label(ctx, node, {}, host)
    assert [run.text for run in style.runs] == ["ab ", chr(linebreak.INLINE)]
    items = labels.picture_items(ctx, node, text, style, size, layout.IDENTITY, host, None, 7)
    (cap,) = [item for item in items if item.kind == "image"]
    advance = linebreak.estimate(style.size).advance("ab ")
    line = 1.25 * style.size
    assert (cap.matrix[4], cap.size, cap.owner) == (pytest.approx(advance), (64.0, 32.0), 7)
    assert cap.matrix[5] == pytest.approx(-(32.0 - line) / 2)  # centred on the line: it starts above a top plane
    assert labels.picture_items(ctx, _label("x", None), "x", textstyle.STextStyle(), size, layout.IDENTITY,
                                host, None, 7) == []  # fmt: skip


def test_a_font_color_is_a_palette_entrys_name_or_hex_and_the_paint_darkens_it(monkeypatch):
    entry = {"e12ebfee": "Anno117_TextIcon_Light", "46a17a33": 3}
    files = SimpleNamespace(of_kind=lambda kind: [SimpleNamespace(key="pal")], root=lambda key: {"Colors": [entry]})
    ctx = SimpleNamespace(m_files=_Weak(files), palette=lambda guid: {3: (0xE4, 0xD9, 0xCC)})
    monkeypatch.setattr(labels.phoenixedit, "objects", lambda root, name: root[name])
    monkeypatch.setattr(labels.phoenixfields, "get", lambda node, name, default=None: node.get(name, default))
    labels.reset_color_names()
    runs = labels.text_runs(ctx, textmarkup.parse(
        "<font color='Anno117_TextIcon_Light'><b>a</b></font><font color='#FF8000'>b</font><font color='No'>c</font>"
    ))  # fmt: skip
    assert [run.color for run in runs] == [(0xE4, 0xD9, 0xCC), (255, 128, 0), None] and runs[0].is_bold
    assert labels.font_color(ctx, "#12") is None
    assert labels.text_runs(ctx, textmarkup.parse("plain<br/>text")) == ()  # one look: nothing to cut at
    style = textstyle.STextStyle(color=(200, 200, 200), runs=runs)
    labels.shade(style, (255, 0, 255))
    assert style.color == (200, 0, 200) and style.runs[1].color == (255, 0, 0) and style.runs[2].color is None


class _Weak:
    """A files stand-in a weak dictionary can key."""

    def __init__(self, files) -> None:
        self.of_kind, self.root = files.of_kind, files.root


def test_a_key_cap_is_as_large_as_the_widget_its_tag_places(tmp_path):
    ctx, host = _context(tmp_path)
    text, style, _ = labels.label(ctx, _label(f"{KEY_CAP} Build", LIBRARY), {}, host)
    assert text.startswith("<custom-entity") and style.is_html and style.inline == ((64.0, 32.0),)
    line = 1.25 * style.size  # the estimate's line: the key cap is taller and counts whole
    assert style.shown == pytest.approx((64.0 + len(" Build") * 0.5 * style.size, line + (32.0 - line)))
    _, unnamed, _ = labels.label(ctx, _label(f"{KEY_CAP} Build", None), {}, host)
    assert unnamed.inline == (None,)  # no library: a square of the line's height stands in [I]
