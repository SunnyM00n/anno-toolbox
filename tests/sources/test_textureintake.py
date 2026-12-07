import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from tests.ddsfiles import make_bc7_dds, make_dxt1_dds, rgba8_dds
from tests.formats.formatfakes import write_rda

from annotoolbox.models.textures.imagehead import SImageHead
from annotoolbox.sources import textureintake, textureintake2070
from annotoolbox.sources.overlay import CSourceTree
from annotoolbox.sources.textureintake import CIntakeError, CTextureIntake, check_heads, scale_box

DIFFUSE = "data/graphics/x_diff_0.dds"
NORMAL = "data/graphics/x_norm_0.dds"
ATLAS = "data/gui/icons_0.dds"
CONFIG = "data/config/a.xml"


def picture(size: int = 8, opaque: bool = False) -> np.ndarray:
    """A picture whose every texel differs from its neighbours, with an alpha it uses (unless ``opaque``)."""
    y, x = np.mgrid[0:size, 0:size]
    out = np.stack([x * 30 % 256, y * 30 % 256, (x + y) * 15 % 256, 255 - (x * y) % 128], axis=-1).astype(np.uint8)
    if opaque:
        out[..., 3] = 255
    return out


def normals(size: int = 8) -> np.ndarray:
    y, x = np.mgrid[0:size, 0:size]
    red, green = 96 + x * 8, 160 - y * 8
    return np.stack([red, green, np.full_like(x, 255), np.full_like(x, 200)], axis=-1).astype(np.uint8)


def enlarged(pixels: np.ndarray, scale: int = 2) -> np.ndarray:
    return np.repeat(np.repeat(pixels, scale, axis=0), scale, axis=1)


def write(root: Path, files: dict[str, bytes]) -> Path:
    for key, data in files.items():
        (root / key).parent.mkdir(parents=True, exist_ok=True)
        (root / key).write_bytes(data)
    return root


@pytest.fixture
def game(tmp_path: Path) -> Path:
    """A 2070 tree of one extracted archive: a diffuse, a normal map, an icon atlas and a config."""
    files = {
        DIFFUSE: rgba8_dds(picture()),
        NORMAL: rgba8_dds(normals()),
        ATLAS: rgba8_dds(picture(16)),
        CONFIG: b"<a/>",
    }
    write(tmp_path / "game" / "data0", files)
    return tmp_path / "game"


def tree_with(game: Path, set_root: Path) -> CSourceTree:
    return CSourceTree(game, intake=textureintake2070.intake(set_root))


def test_without_an_intake_the_tree_reads_exactly_as_before(game, tmp_path):
    plain = CSourceTree(game)
    switched_off = CSourceTree(game, intake=None)
    (tmp_path / "set").mkdir()
    empty_set = tree_with(game, tmp_path / "set")
    for key in (DIFFUSE, NORMAL, ATLAS, CONFIG):
        for tree in (switched_off, empty_set):
            assert tree.read_bytes(key) == plain.read_bytes(key)
            assert tree.resolve(key) == plain.resolve(key)
            assert tree.locate(key) == plain.locate(key)
            assert tree.texture_scale(key) == 1
    assert switched_off.texture_intake_report() == [] and empty_set.texture_intake_report() == []


def test_an_accepted_replacement_is_read_in_place_of_the_game_file_with_its_scale(game, tmp_path):
    larger = rgba8_dds(enlarged(picture()))
    set_root = write(tmp_path / "set", {DIFFUSE: larger})
    tree = tree_with(game, set_root)
    assert tree.read_bytes(DIFFUSE) == larger
    assert tree.resolve(DIFFUSE) == set_root / DIFFUSE
    assert tree.resolve_texture("data/graphics/x_diff.png") == set_root / DIFFUSE  # the config's name finds it too
    assert tree.texture_scale(DIFFUSE) == 2
    assert tree.original_size(DIFFUSE) == (8, 8)
    assert tree.locate(DIFFUSE).endswith("x_diff_0.dds") and "set" in tree.locate(DIFFUSE)
    assert tree.read_bytes(NORMAL) == CSourceTree(game).read_bytes(NORMAL)  # the rest stays the game's
    (used,) = tree.texture_intake_report()
    assert (used.is_used, used.scale, used.size_px, used.original_size_px) == (True, 2, (16, 16), (8, 8))


def refused(game: Path, tmp_path: Path, files: dict[str, bytes], metadata: dict | None = None) -> str:
    """The reason the one replacement in ``files`` is refused; the tree then reads the game's file."""
    if metadata is not None:
        files = {**files, "intake.json": json.dumps(metadata).encode()}
    tree = tree_with(game, write(tmp_path / "set", files))
    (key,) = [key for key in files if key != "intake.json"]
    assert tree.read_bytes(key) == CSourceTree(game).read_bytes(key)
    assert tree.texture_scale(key) == 1
    (record,) = tree.texture_intake_report()
    assert not record.is_used
    return record.problem


@pytest.mark.parametrize(
    ("replacement", "reason"),
    [
        (rgba8_dds(picture(12)), "no whole multiple"),
        (rgba8_dds(picture(16)[:, :8]), "scaled alike"),
        (rgba8_dds(picture(4)), "no whole multiple"),
        (rgba8_dds(enlarged(picture()), is_srgb=True), "colour space"),
        (make_dxt1_dds(16, 16), "keeps no alpha"),
        (rgba8_dds(255 - enlarged(picture())), "not the original's picture"),
        (rgba8_dds(enlarged(picture(opaque=True))), "opaque throughout"),
        (b"DDS " + bytes(20), "not a DDS"),
    ],
    ids=["one and a half", "another aspect", "smaller", "srgb", "no alpha", "another picture", "opaque", "no head"],
)
def test_a_replacement_that_fails_a_check_is_refused_and_the_game_file_read(game, tmp_path, replacement, reason):
    assert reason in refused(game, tmp_path, {DIFFUSE: replacement})


def test_a_replacement_of_another_file_kind_or_a_cube_for_a_flat_picture_is_refused():
    flat = SImageHead("dds", 8, 8, "RGBA8", has_alpha=True)
    with pytest.raises(CIntakeError, match="a png for a dds"):
        check_heads(flat, SImageHead("png", 16, 16, "png6", has_alpha=True), textureintake.COLOR)
    with pytest.raises(CIntakeError, match="6 faces"):
        check_heads(flat, SImageHead("dds", 16, 16, "RGBA8", faces=6, has_alpha=True), textureintake.COLOR)
    with pytest.raises(CIntakeError, match="power of two"):
        check_heads(flat, SImageHead("dds", 24, 24, "RGBA8", has_alpha=True), textureintake.COLOR)
    odd = SImageHead("dds", 3, 3, "DXT5", has_alpha=True, is_block_compressed=True)
    with pytest.raises(CIntakeError, match="not whole blocks"):
        check_heads(odd, replace(odd, width_px=9, height_px=9), textureintake.COLOR)
    assert check_heads(flat, SImageHead("dds", 32, 32, "BC7", has_alpha=True, is_block_compressed=True), "colour") == 4


def test_a_normal_map_keeps_its_format_and_its_normals(game, tmp_path):
    swapped = enlarged(normals())[..., [1, 0, 2, 3]]
    assert "normals" in refused(game, tmp_path, {NORMAL: rgba8_dds(swapped)})
    assert "normal map in BC7" in refused(game, tmp_path / "b", {NORMAL: make_bc7_dds(16, 16)})


def test_a_repainted_file_may_change_its_colors_but_not_drop_its_alpha(game, tmp_path):
    repainted = enlarged(picture())
    repainted[..., :3] = 255 - repainted[..., :3]
    stated = {"textures": {DIFFUSE: {"is_repainted": True, "origin": "a test", "license": "CC0"}}}
    files = {DIFFUSE: rgba8_dds(repainted), "intake.json": json.dumps(stated).encode()}
    tree = tree_with(game, write(tmp_path / "set", files))
    assert tree.texture_scale(DIFFUSE) == 2
    (record,) = tree.texture_intake_report()
    assert (record.origin, record.license) == ("a test", "CC0")
    repainted[..., 3] = 255
    stated_again = {"textures": {DIFFUSE: {"is_repainted": True}}}
    assert "opaque" in refused(game, tmp_path / "b", {DIFFUSE: rgba8_dds(repainted)}, stated_again)


def test_the_stated_original_size_and_scale_are_checked_never_taken(game, tmp_path):
    larger = {DIFFUSE: rgba8_dds(enlarged(picture()))}
    wrong_size = {"textures": {DIFFUSE: {"original_size": [16, 16]}}}
    assert "made for an original of 16 x 16" in refused(game, tmp_path, larger, wrong_size)
    wrong_scale = {"textures": {DIFFUSE: {"scale": 4}}}
    assert "stated scale 4, measured 2" in refused(game, tmp_path / "b", larger, wrong_scale)


def test_a_file_the_game_lacks_or_not_a_texture_is_never_used(game, tmp_path):
    files = {"data/graphics/new_diff_0.dds": rgba8_dds(picture()), CONFIG: b"<b/>"}
    tree = tree_with(game, write(tmp_path / "set", files))
    assert not tree.exists("data/graphics/new_diff_0.dds")
    assert tree.read_bytes(CONFIG) == b"<a/>"
    problems = {record.key: record.problem for record in tree.texture_intake_report()}
    assert problems == {
        CONFIG: "not a texture the game part takes",
        "data/graphics/new_diff_0.dds": "the game has no file at this path",
    }


def test_a_set_in_one_archive_is_read_and_copied_out_for_a_real_path(game, tmp_path):
    larger = rgba8_dds(enlarged(picture()))
    archive = write_rda(tmp_path / "hd.rda", [(0, {DIFFUSE: larger})])
    tree = tree_with(game, archive)
    assert tree.read_bytes(DIFFUSE) == larger
    assert tree.resolve(DIFFUSE).read_bytes() == larger
    assert tree.locate(DIFFUSE) == f"hd.rda!{DIFFUSE}"


@pytest.mark.parametrize(
    "metadata",
    [
        b"{not json",
        b"[1, 2]",
        b'{"textures": []}',
        b'{"textures": {"a.dds": 3}}',
        b'{"textures": {"a.dds": {"original_size": [8]}}}',
        b'{"textures": {"a.dds": {"scale": 1.5}}}',
        b'{"license": 7}',
        b'{"textures": {"a.dds": {"is_repainted": "yes"}}}',
        bytes([0xFF, 0xFE]),
    ],
)
def test_an_intake_json_that_does_not_read_raises_the_intake_error(tmp_path, metadata):
    with pytest.raises(CIntakeError):
        CTextureIntake(write(tmp_path / "set", {"intake.json": metadata}))


def test_a_damaged_archive_raises_the_intake_error(tmp_path):
    (tmp_path / "hd.rda").write_bytes(b"not an archive")
    with pytest.raises(CIntakeError):
        CTextureIntake(tmp_path / "hd.rda")


def test_the_option_or_the_environment_switches_it_on(tmp_path, monkeypatch):
    monkeypatch.delenv(textureintake.ENV, raising=False)
    assert textureintake2070.intake(None) is None
    monkeypatch.setenv(textureintake.ENV, str(write(tmp_path / "set", {DIFFUSE: b""})))
    assert textureintake2070.intake(None).keys() == [DIFFUSE]
    with pytest.raises(FileNotFoundError):
        textureintake2070.intake(tmp_path / "missing")


def test_the_fingerprint_changes_with_the_set(tmp_path):
    set_root = write(tmp_path / "set", {DIFFUSE: b"one"})
    before = CTextureIntake(set_root).fingerprint()
    write(set_root, {DIFFUSE: b"other bytes"})
    assert CTextureIntake(set_root).fingerprint() != before


def test_a_box_scales_by_the_decoded_picture_over_the_original():
    assert scale_box((46, 0, 46, 46), (368, 184), (184, 92)) == (92, 0, 92, 92)
    assert scale_box((46, 0, 46, 46), (92, 46), (184, 92)) == (23, 0, 23, 23)  # a smaller mip level
    assert scale_box((1, 2, 3, 4), (10, 10), (0, 0)) == (1, 2, 3, 4)


def test_2070_names_its_normal_maps_and_takes_picture_files():
    assert textureintake2070.map_kind(NORMAL) == textureintake.NORMAL
    assert textureintake2070.map_kind(DIFFUSE) == textureintake.COLOR
    assert textureintake2070.is_texture(ATLAS) and not textureintake2070.is_texture(CONFIG)
