"""Several meshes in one glTF at their places (``exporting.assembly``): the nodes and their matrices, the textures kept
apart per mesh file, the meshes that cannot be carried named in the notes."""

from __future__ import annotations

import json

import pytest
from tests import rdmfiles
from tests.ddsfiles import make_dxt1_dds
from tests.exporting.exportingfakes import folder

from annotoolbox.exporting import assembly, run
from annotoolbox.formats import gltf
from annotoolbox.rdm.gltfdoc import EXTRAS

HOUSE, BARN = "data/a/house.rdm", "data/a/barn.rdm"


def moved(x: float, y: float = 0.0, z: float = 0.0) -> tuple[float, ...]:
    return (1.0, 0.0, 0.0, x, 0.0, 1.0, 0.0, y, 0.0, 0.0, 1.0, z, 0.0, 0.0, 0.0, 1.0)


def document(made: run.SMade, name: str = "object.glb") -> dict:
    return gltf.parse_glb(made.files[name])[0]


def files_node(doc: dict) -> list[dict]:
    """The nodes the scene starts from (one per mesh file when there are several)."""
    return [doc["nodes"][index] for index in doc["scenes"][0]["nodes"]]


def test_the_meshes_stand_at_their_places_in_one_document(tmp_path):
    source = folder(tmp_path, {HOUSE: rdmfiles.static_file(), BARN: rdmfiles.static_file()})
    placed = [assembly.SPlaced("Models/0", HOUSE, moved(5, 1, 2)), assembly.SPlaced("Models/1", BARN)]
    made = assembly.assemble(source, placed, "object.glb")
    assert made.status == "written" and list(made.files) == ["object.glb"]
    doc = document(made)
    roots = files_node(doc)
    assert len(roots) == 2 and len(doc["nodes"]) == 6  # a file node and two meshes each
    first, second = roots
    assert first["matrix"][12:15] == [-5.0, 1.0, 2.0]  # the games' x is mirrored into glTF's
    assert "matrix" not in second  # at the origin: nothing to say
    assert first["name"].startswith("Models/0") and second["name"].startswith("Models/1")
    assert [node["name"] for node in doc["nodes"] if "mesh" in node].count("house_lod0") == 2


def test_the_axes_option_keeps_the_stored_values_and_a_gltf_target_writes_its_buffer(tmp_path):
    source = folder(tmp_path, {HOUSE: rdmfiles.static_file()})
    made = assembly.assemble(source, [assembly.SPlaced("a", HOUSE, moved(5))], "object.gltf", run.SOptions(axes="anno"))
    assert sorted(made.files) == ["object.bin", "object.gltf"]
    nodes = json.loads(made.files["object.gltf"])["nodes"]
    placed = [node for node in nodes if "matrix" in node]
    assert placed and placed[0]["matrix"][12] == 5.0


def test_a_mesh_placed_twice_is_two_nodes(tmp_path):
    source = folder(tmp_path, {HOUSE: rdmfiles.static_file()})
    placed = [assembly.SPlaced("a", HOUSE, moved(1)), assembly.SPlaced("b", HOUSE, moved(2))]
    doc = document(assembly.assemble(source, placed, "object.glb"))
    assert len(files_node(doc)) == 2 and [node["matrix"][12] for node in files_node(doc)] == [-1.0, -2.0]


def test_a_texture_goes_to_the_materials_of_its_own_mesh_file_only(tmp_path):
    source = folder(
        tmp_path,
        {
            HOUSE: rdmfiles.static_file(),
            BARN: rdmfiles.static_file(),
            "data/roof_diff_0.dds": make_dxt1_dds(),
            "data/barn_roof.dds": make_dxt1_dds(8, 8),
        },
    )
    placed = [assembly.SPlaced("a", HOUSE), assembly.SPlaced("b", BARN, textures=((0, "data/barn_roof.dds"),))]
    doc = document(assembly.assemble(source, placed, "object.glb"))
    by_file: dict[str, list[dict]] = {}
    for material in doc["materials"]:
        by_file.setdefault(material["extras"][EXTRAS]["file"], []).append(material)
    textured = {
        file: [m["pbrMetallicRoughness"]["baseColorTexture"]["index"] for m in found if "pbrMetallicRoughness" in m]
        for file, found in by_file.items()
    }
    assert len(textured) == 2 and all(len(indexes) == 1 for indexes in textured.values())
    assert len({indexes[0] for indexes in textured.values()}) == 2  # a texture each, not one for both


def test_a_mesh_that_is_missing_or_does_not_read_is_named_and_the_others_go_on(tmp_path):
    source = folder(tmp_path, {HOUSE: rdmfiles.static_file(), "data/a/bad.rdm": b"not a model"})
    placed = [
        assembly.SPlaced("a", "data/a/gone.rdm"),
        assembly.SPlaced("b", "data/a/bad.rdm"),
        assembly.SPlaced("c", HOUSE),
    ]
    made = assembly.assemble(source, placed, "object.glb")
    roots = files_node(document(made))  # one mesh file left: its two meshes are the roots, no file node
    assert made.status == "written" and {node["extras"][EXTRAS]["file"] for node in roots} == {"002-house.rdm"}
    assert any("gone.rdm" in note and "not carried" in note for note in made.notes)
    assert any("bad.rdm" in note and "not carried" in note for note in made.notes)


def test_nothing_to_place_is_a_failed_export_that_says_so(tmp_path):
    source = folder(tmp_path, {})
    made = assembly.assemble(source, [assembly.SPlaced("a", "data/a/gone.rdm")], "object.glb")
    assert made.status == "failed" and not made.files and "no mesh to export" in made.notes
    assert assembly.assemble(source, [], "object.glb").status == "failed"


def test_a_mesh_the_toolchain_refuses_is_dropped_with_its_reason_and_the_rest_is_kept(tmp_path, monkeypatch):
    source = folder(tmp_path, {HOUSE: rdmfiles.static_file(), BARN: rdmfiles.static_file()})
    real = assembly.rdmgltf.export
    calls = []

    def refusing(sources, animations, textures, options):
        calls.append([item.name for item in sources])
        if any(item.name.startswith("000-") for item in sources):
            raise assembly.rdmgltf.CExportError("000-house.rdm: mesh 'x': no geometry")
        return real(sources, animations, textures, options)

    monkeypatch.setattr(assembly.rdmgltf, "export", refusing)
    placed = [assembly.SPlaced("a", HOUSE), assembly.SPlaced("b", BARN, moved(3))]
    made = assembly.assemble(source, placed, "object.glb")
    assert len(calls) == 2 and made.status == "written"
    assert any(HOUSE in note and "no geometry" in note for note in made.notes)
    roots = files_node(document(made))  # the barn alone: each of its meshes is placed
    assert {node["extras"][EXTRAS]["file"] for node in roots} == {"001-barn.rdm"}
    assert [node["matrix"][12] for node in roots] == [-3.0, -3.0]


@pytest.mark.parametrize("should_mirror", [True, False])
def test_the_placement_is_turned_with_the_mirror_so_a_point_lands_where_the_game_puts_it(should_mirror):
    turn = (0.0, 0.0, 1.0, 4.0, 0.0, 1.0, 0.0, 0.0, -1.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 1.0)  # a quarter turn, moved
    matrix = assembly.column_major(turn, should_mirror)
    point = (1.0, 2.0, 3.0)  # a vertex in the file; the mirror flips its x
    local = (-point[0], point[1], point[2]) if should_mirror else point
    lifted = [sum(matrix[4 * column + row] * value for column, value in enumerate((*local, 1.0))) for row in range(3)]
    game = [sum(turn[4 * row + column] * value for column, value in enumerate((*point, 1.0))) for row in range(3)]
    expected = [-game[0], game[1], game[2]] if should_mirror else game
    assert lifted == pytest.approx(expected)
