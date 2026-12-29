"""What the object builder exports of the open object (``objbuild.objexport``): the scene's meshes as placed meshes
with the notes of what a glTF leaves out, the files the scene references, and the snapshot of the edited bytes."""

from __future__ import annotations

import numpy as np
import pytest
from tests.objbuild.objbuildfakes import HOUSE_CFG as HOUSE
from tests.objbuild.objbuildfakes import SHARED_HOUSE_CFG as SHARED
from tests.objbuild.objbuildfakes import objbuild_game as game  # noqa: F401
from tests.rdmfiles import static_file

from annotoolbox.infra.i18n import trn
from annotoolbox.modelkit.modelscene import CScene, SOptions, SPart
from annotoolbox.models.cfg import cfgdoc
from annotoolbox.objbuild import objexport
from annotoolbox.objbuild.objdoc import CObjectDoc

MESH = "shared/base/house/rdm/house_lod0.rdm"


def lifted(obj: CObjectDoc, height: str) -> None:
    node = next(n for n in obj.document("cfg").root.iter() if n.name == "Position.y")
    obj.apply("cfg", cfgdoc.set_value(node, height))


def test_the_scenes_meshes_are_placed_where_the_edits_put_them(game):  # noqa: F811
    obj = CObjectDoc.open(game, HOUSE, "anno117")
    lifted(obj, "2.5")
    placed, notes = objexport.placements(obj.scene(SOptions()), has_info=True, has_feedback=True)
    (house,) = placed
    assert house.mesh == MESH and house.matrix[7] == pytest.approx(2.5) and len(house.matrix) == 16
    assert house.textures == ((0, "data/base/house/wall.psd"),)  # the config's material, resolved or not
    assert trn("objects.export_not_sequences", 1) in notes  # the config's sequence is not in a glTF
    assert any("info file" in note for note in notes) and any("feedback file" in note for note in notes)
    quiet = objexport.placements(obj.scene(SOptions()))[1]
    assert not any("info file" in note or "feedback file" in note for note in quiet)


def test_parts_a_glTF_cannot_hold_are_counted_not_dropped_silently():
    scene = CScene("a.cfg", "anno117")
    scene.m_parts = [
        SPart("Models/0", "a.rdm", np.identity(4), banner={"positions": []}),
        SPart("Models/1", "b.rdm", np.identity(4), when=(1,)),
        SPart("Models/2", "c.rdm", np.identity(4), cloth=object()),
    ]
    placed, notes = objexport.placements(scene)
    assert [item.name for item in placed] == ["Models/1", "Models/2"]  # a card has no mesh
    assert notes == [
        trn("objects.export_not_cards", 1),
        trn("objects.export_not_states", 1),
        trn("objects.export_not_cloth", 1),
    ]


def test_an_empty_scene_places_nothing_and_says_nothing():
    assert objexport.placements(CScene("a.cfg", "anno117")) == ([], [])


def test_the_files_of_the_object_come_first_then_what_its_scene_found(game):  # noqa: F811
    obj = CObjectDoc.open(game, HOUSE, "anno117")
    scene = obj.scene(SOptions())
    found = objexport.referenced_files(scene, obj.m_files, obj.object_files())
    assert found[:3] == [SHARED, "data/base/house/house.ifo", "data/base/house/house.fc"]
    assert MESH in found and len(found) == len(set(found))  # each once
    assert objexport.referenced_files(CScene("a.cfg", "anno117"), obj.m_files, ["x.cfg"]) == ["x.cfg"]


def test_the_levels_of_detail_of_a_mesh_go_with_it(game, tmp_path):  # noqa: F811
    (tmp_path / "117" / "shared/base/house/rdm/house_lod1.rdm").write_bytes(static_file())
    from annotoolbox.sources import gametree

    tree = gametree.loose_tree(tmp_path / "117", "Anno 117")
    tree.m_game = "anno117"
    obj = CObjectDoc.open(tree, HOUSE, "anno117")
    found = objexport.referenced_files(obj.scene(SOptions()), obj.m_files, [])
    assert MESH in found and "shared/base/house/rdm/house_lod1.rdm" in found


def test_a_snapshot_holds_the_edits_of_its_moment_and_ignores_later_ones(game):  # noqa: F811
    obj = CObjectDoc.open(game, HOUSE, "anno117")
    lifted(obj, "2.5")
    snapshot = obj.snapshot()
    assert b"<Position.y>2.5" in snapshot.read(SHARED) and snapshot.read(SHARED) == obj.document("cfg").to_bytes()
    lifted(obj, "7")
    assert b"<Position.y>2.5" in snapshot.read(SHARED)  # the snapshot is fixed
    assert b"<Position.y>7" in obj.m_files.read(SHARED)
    assert game.read(SHARED) != snapshot.read(SHARED)  # the game's own file is untouched
