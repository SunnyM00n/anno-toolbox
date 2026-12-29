"""The provenance sidecar without Qt: the links of a converted scene both ways, its file, and what a write records."""

from __future__ import annotations

import pytest
from tests.uiedit.uieditfixtures import ui_tree  # noqa: F401

from annotoolbox.uiengine import docwrite, provenance, uifiles
from annotoolbox.uimodel.evidence import EEvidence, SProvenance
from annotoolbox.uimodel.records import EResourceKind, SNode, SProperty, SResource, SScene, SUiDoc
from annotoolbox.uimodel.roles import ERole
from annotoolbox.uimodel.values import EValueKind

SCENE = "5f0a4d2e-0000-4000-8000-000000000002"


def _links() -> provenance.CLinks:
    return provenance.CLinks(
        SCENE,
        [
            provenance.SLink("Frame", "flash", "map", "7"),
            provenance.SLink("FrameShadow", "flash", "map", "7", EEvidence.OWN.value),
            provenance.SLink("Title", "flash", "map", "9"),
        ],
    )


def test_a_link_answers_both_ways_and_one_node_may_be_several_instances():
    links = _links()
    assert links.source_of("Title") == provenance.SLink("Title", "flash", "map", "9")
    assert links.source_of("Nothing") is None
    assert links.instances_of("map", "7") == ["Frame", "FrameShadow"]
    assert links.instances_of("map", "8") == [] and len(links) == 3


def test_the_sidecar_is_kept_and_read_back_whole(tmp_path):
    path = provenance.save(_links(), tmp_path / "links")
    assert path == provenance.sidecar_path(tmp_path / "links", SCENE) and path.is_file()
    again = provenance.load(tmp_path / "links", SCENE)
    assert again.m_links == _links().m_links and again.m_scene == SCENE


def test_no_sidecar_a_damaged_one_or_one_of_another_layout_means_no_links(tmp_path):
    assert len(provenance.load(tmp_path, SCENE)) == 0
    provenance.sidecar_path(tmp_path, SCENE).write_text("{not json", encoding="utf-8")
    assert len(provenance.load(tmp_path, SCENE)) == 0
    provenance.sidecar_path(tmp_path, SCENE).write_text(
        '{"version": 99, "links": [{"instance": "a"}]}', encoding="utf-8"
    )
    assert len(provenance.load(tmp_path, SCENE)) == 0
    provenance.sidecar_path(tmp_path, SCENE).write_text("[1, 2]", encoding="utf-8")
    assert len(provenance.load(tmp_path, SCENE)) == 0


def test_a_node_without_provenance_has_no_link():
    assert provenance.link_of("x", None) is None
    assert provenance.link_of("x", SProvenance("flash", "map", "3")) == provenance.SLink("x", "flash", "map", "3")


@pytest.fixture
def files(ui_tree):  # noqa: F811
    return uifiles.CUiFiles(ui_tree)


def _document() -> SUiDoc:
    picture = SNode("1", ERole.PLAIN_IMAGE, "image", "Frame", provenance=SProvenance("flash", "map", "11"))
    text = SNode("2", ERole.OTHER, "label", "Title", provenance=SProvenance("flash", "map", "12"))
    loose = SNode("3", ERole.OTHER, "label", "Loose")  # a node with no provenance
    root = SNode("0", ERole.SCENE_ROOT, "template", "Screen", (picture, text, loose))
    doc = SUiDoc("fake", [SScene("Screen", root)], resources=[SResource(EResourceKind.PICTURE, "frame")])
    doc.properties["1"] = (
        SProperty("Position", EValueKind.TEXT, (0.0, 0.0)),
        SProperty("Size", EValueKind.TEXT, (40.0, 20.0)),
        SProperty("Picture", EValueKind.TEXT, "frame"),
    )
    for key in ("2", "3"):
        doc.properties[key] = (
            SProperty("Position", EValueKind.TEXT, (1.0, 1.0)),
            SProperty("Size", EValueKind.TEXT, (30.0, 10.0)),
            SProperty("Text", EValueKind.TEXT, "x"),
        )
    return doc


def test_a_write_records_the_source_node_of_each_instance_it_made(files):
    written = docwrite.write_scene(files, _document(), docwrite.SWriteOptions(file_guid=SCENE))
    links = provenance.CLinks(written.scene, written.links)
    assert [link.instance for link in links.m_links] == ["Frame", "Title"]  # "Loose" has no source to name
    assert links.source_of("Title") == provenance.SLink("Title", "flash", "map", "12")
    assert links.instances_of("map", "11") == ["Frame"]
