"""``uiengine/docwrite``: a transfer document written as a widget file and image assets, read back through the
editor's own readers."""

from __future__ import annotations

import pytest

from annotoolbox.formats import phoenix, phoenixedit, phoenixread, phoenixwrite
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.uiengine import docwrite, elements, uifiles
from annotoolbox.uimodel.records import EResourceKind, SNode, SProperty, SResource, SScene, SUiDoc
from annotoolbox.uimodel.roles import ERole
from annotoolbox.uimodel.values import EValueKind

SCENE_GUID = "5f0a4d2e-0000-4000-8000-000000000001"


def _property(key: str, value) -> SProperty:
    return SProperty(key, EValueKind.TEXT, value)


def _document() -> SUiDoc:
    picture = SNode("1", ERole.PLAIN_IMAGE, "image", "Frame")
    text = SNode("2", ERole.OTHER, "label", "Title")
    group = SNode("3", ERole.LAYOUT_GROUP, "group", "Group")
    root = SNode("0", ERole.SCENE_ROOT, "template", "Screen", (picture, text, group))
    doc = SUiDoc("fake", [SScene("Screen", root)], resources=[SResource(EResourceKind.PICTURE, "frame")])
    doc.properties["1"] = (
        _property("Position", (100.0, 50.0)), _property("Size", (400.0, 200.0)), _property("Picture", "frame"),
        _property("Alpha", 0.5), _property("Tint", (255, 0, 0)),
    )  # fmt: skip
    doc.properties["2"] = (
        _property("Position", (110.0, 60.0)), _property("Size", (300.0, 40.0)), _property("Text", "Hello"),
        _property("FontPx", 48.0), _property("AlignX", 1), _property("Wrap", True),
    )  # fmt: skip
    return doc


@pytest.fixture
def files(ui_tree):
    return uifiles.CUiFiles(ui_tree)


def _written(files, **more):
    options = docwrite.SWriteOptions(file_guid=SCENE_GUID, **more)
    return docwrite.write_scene(files, _document(), options)


def _instances(written, files):
    root = phoenixread.load(written.files[phoenix.GENERATED + SCENE_GUID], files.m_schema).m_root
    return {element.name: element for element in elements.tree(root).walk() if element.kind != "template"}


def test_a_scene_is_a_widget_file_with_its_picture_and_label_at_their_places(files):
    written = _written(files)
    found = _instances(written, files)
    assert set(found) == {"Frame", "Title"} and written.scene == SCENE_GUID
    assert fields.get(found["Frame"].node, "Position") == (100.0, 50.0, 0.0)
    assert fields.get(found["Title"].node, "Position") == (110.0, 60.0, 0.0)
    assert fields.get(found["Frame"].node, "AlphaTint") == 0.5 and fields.get(found["Title"].node, "Text") == "Hello"
    assert written.notes == ["Group: a group with nothing to write"]


def test_a_picture_is_an_image_asset_of_the_size_it_is_drawn_at(files):
    written = _written(files, picture_path=lambda key: f"data/mine/{key}.png")
    (need,) = written.pictures
    assert (need.key, need.size_px, need.image_id) == ("frame", (400.0, 200.0), "data/mine/frame_400x200.png")
    asset = phoenixread.load(written.files[phoenix.GENERATED + need.guid], files.m_schema).m_root
    assert fields.get(asset, "ImageId") == need.image_id and fields.get(asset, "Size") == (400.0, 200.0)
    found = _instances(written, files)
    assert fields.get(found["Frame"].node, "Image") == need.guid
    colour = fields.color_of(found["Frame"].node, "ColorTint")
    assert colour is not None and colour[2] == (255, 0, 0)


def test_the_reference_scale_takes_source_pixels_to_1080p_and_a_labels_size_is_its_scale(files):
    written = _written(files, reference_scale=1080 / 1024, base_font_px=24.0)
    found = _instances(written, files)
    assert fields.get(found["Frame"].node, "Position")[1] == pytest.approx(50 * 1080 / 1024, abs=1e-2)
    factor = 48.0 * 1080 / 1024 / 24.0
    assert fields.get(found["Title"].node, "Scale")[0] == pytest.approx(factor)
    assert fields.get(found["Title"].node, "TextPlane")[0] == pytest.approx(300 * 1080 / 1024 / factor, abs=1e-2)
    assert fields.get(found["Title"].node, "HorizontalOverflow") == docwrite.WRAP
    assert fields.get(found["Title"].node, "AlignmentX") == 1


def test_a_picture_the_document_does_not_carry_and_an_empty_one_are_left_out_with_a_note(files):
    doc = _document()
    doc.properties["1"] = (
        _property("Position", (0.0, 0.0)),
        _property("Size", (10.0, 10.0)),
        _property("Picture", "gone"),
    )
    doc.properties["3"] = ()
    written = docwrite.write_scene(files, doc, docwrite.SWriteOptions(file_guid=SCENE_GUID))
    assert "Frame: no picture 'gone': left out" in written.notes and written.pictures == []
    doc.properties["1"] = (_property("Size", (0.0, 5.0)), _property("Picture", "frame"))
    assert docwrite.write_scene(files, doc, docwrite.SWriteOptions(file_guid=SCENE_GUID)).pictures == []


def test_the_written_file_reads_and_writes_back_byte_for_byte(files):
    written = _written(files)
    for name, data in written.files.items():
        loaded = phoenixread.load(data, files.m_schema)
        assert phoenixedit.objects(loaded.m_root, "WidgetInstances") is not None
        assert phoenixwrite.save(loaded) == data, name


def test_a_document_without_a_scene_cannot_be_written(files):
    with pytest.raises(ValueError, match="no scene"):
        docwrite.write_scene(files, SUiDoc("fake"))


def test_a_scene_named_alone_gets_the_same_guid_each_time(files):
    first = docwrite.write_scene(files, _document()).scene
    assert docwrite.write_scene(files, _document()).scene == first != SCENE_GUID
