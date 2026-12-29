"""The rendering quality of 117 and 1800 (``render.quality``): the game's presets and area levels with the games' own
values of their quality levels, Custom kept and read back, a released settings file's names, the player's engine.ini
followed, the older games at their best, what a quality changes in the level of detail (draw distance), what makes a
game frame anew, maps uploaded from a coarser level; with an installed game (``ANNO117_DIR``, ``ANNO1800_DIR``) its
engine settings read."""

from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from annotoolbox.render import cull, quality

LEVELS = "".join(
    f"<QualityLevel{k}><ViewDistance>{500 + k}</ViewDistance><LODDistances><LOD0>9</LOD0></LODDistances>"
    f"<MinimumObjectSizeInPixels>{20 - k}</MinimumObjectSizeInPixels><LODBias>{0.25 * (k + 1)}</LODBias>"
    f"</QualityLevel{k}>"
    for k in range(5)
)


def test_a_preset_sets_the_games_areas_and_takes_the_values_of_their_levels():
    records = quality.game_levels(LEVELS)
    assert len(records) == 5 and records[2] == {
        "ViewDistance": 502.0,
        "MinimumObjectSizeInPixels": 18.0,
        "LODBias": 0.75,
    }
    low, ultra = quality.preset("anno117", "Low", records), quality.preset("anno117", "UltraHigh", records)
    assert low.levels == (0,) * len(quality.AREAS) and ultra.levels == tuple(quality.AREAS.values())
    assert (low.level, low.lod_bias, low.min_pixels) == (0, 0.25, 20.0)
    assert (ultra.level, ultra.lod_bias, ultra.min_pixels) == (4, 1.25, 16.0)
    assert not low.tessellation and not low.ssao and ultra.view_distance == quality.INFINITE
    assert low.render_scale == ultra.render_scale == 1.0  # the game's presets keep the resolution
    high = quality.preset("anno117", "High")  # Terrain and Texture top at 2: High has them at the top already
    assert (high.area("Shadow"), high.area("Terrain"), high.area("Texture"), high.dropped_levels) == (2, 2, 2, 0)
    vanilla = quality.preset("anno117", "Medium")  # no file: vanilla 117's level 1
    assert (vanilla.lod_bias, vanilla.min_pixels, vanilla.ssr) == (0.5, 15.0, False)
    assert quality.preset("anno1800", "Medium", records).lod_bias == 0.5  # 1800's file has no LODBias: ours stays 1
    assert quality.preset("anno1800", "High").lod_bias == 1.0


def test_the_older_games_draw_at_their_best_and_an_unset_game_at_medium():
    assert quality.resolve("anno2070", "Low").preset == "UltraHigh"
    got = quality.resolve("anno117", None)  # the test's player has no engine.ini (conftest)
    assert got.preset == "Medium" == quality.DEFAULT and not got.is_player_setting
    assert quality.resolve("anno117", "nonsense").preset == quality.DEFAULT


def test_a_released_settings_files_presets_map_to_the_games_names_once():
    """Toolbox 0.3 kept ``low`` .. ``ultra`` and a Custom record with its ``base``: they read as the game's."""
    assert quality.resolve("anno117", "ultra").preset == "UltraHigh" and quality.map_released("medium") == "Medium"
    old = {"preset": "custom", "base": "high", "render_scale": 0.6, "shadow_size": 1024, "particles": 7}
    got = quality.resolve("anno117", old)
    high = quality.preset("anno117", "High")
    assert got.preset == quality.CUSTOM and got.levels == high.levels and got.render_scale == 0.6
    assert got.shadow_size == high.shadow_size and got.particles == high.particles  # now from the levels


def test_a_custom_quality_is_kept_and_read_back():
    levels = {**quality.preset_levels("Low"), "Shadow": 4, "Texture": 2}
    custom = replace(quality.derive("anno117", quality.CUSTOM, levels), render_scale=0.75)
    stored = quality.store(custom)
    assert stored["preset"] == quality.CUSTOM and stored["levels"]["Shadow"] == 4
    back = quality.resolve("anno117", stored)
    assert back == custom and (back.shadow_cascades, back.dropped_levels, back.render_scale) == (4, 0, 0.75)
    assert quality.store(quality.preset("anno117", "High")) == "High"


def test_a_hand_edited_custom_quality_keeps_the_defaults_for_what_it_cannot_read():
    stored = {"preset": quality.CUSTOM, "levels": {"Shadow": "x", "Object": 9, "Water": True}, "render_scale": "fast"}
    got = quality.resolve("anno117", stored)  # raised ValueError and TypeError: the view did not open
    medium = quality.preset("anno117", "Medium")
    assert got.area("Shadow") == medium.area("Shadow") and got.area("Object") == 4 and got.render_scale == 1.0
    assert got.area("Water") == medium.area("Water")
    assert quality.resolve("anno117", {"preset": quality.CUSTOM, "levels": None}).levels == medium.levels
    odd = "<QualityLevel0><LODBias>-</LODBias><ViewDistance>1.2.3</ViewDistance><MinimumObjectSizeInPixels>9</MinimumObjectSizeInPixels></QualityLevel0>"
    assert quality.game_levels(odd) == [{"MinimumObjectSizeInPixels": 9.0}]


PLAYER_INI = {
    "RenderEngine": {
        "QualitySetting": "UltraHigh",
        "Custom": {"Water": 3, "Lighting": 3, "Shadow": 4, "Terrain": 2, "Texture": 2, "AA": 3, "Object": 4,
                   "ViewDistance": 4, "Raytracing": 3, "FeedbackQualityLevel": 4},
    }
}  # fmt: skip


def test_without_a_setting_the_view_follows_the_players_engine_ini(tmp_path, monkeypatch):
    got = quality.resolve("anno117", None, player_text=json.dumps(PLAYER_INI))
    assert got.is_player_setting and got.preset == "UltraHigh" and got.levels == tuple(quality.AREAS.values())
    assert quality.store(got) is None  # following the game keeps nothing in the settings
    custom = {"RenderEngine": {"QualitySetting": "Custom", "Custom": {"Shadow": 1, "Object": 7}}}
    got = quality.resolve("anno117", None, player_text=json.dumps(custom))
    assert got.preset == quality.CUSTOM and (got.area("Shadow"), got.area("Object")) == (1, 4)
    assert quality.resolve("anno117", "Low", player_text=json.dumps(PLAYER_INI)).preset == "Low"  # a setting wins
    ini = tmp_path / "engine.ini"
    ini.write_text(json.dumps(PLAYER_INI), encoding="utf-8", newline="\n")
    monkeypatch.setenv(quality.PLAYER_FILE_ENV, str(ini))
    assert (
        quality.resolve("anno117", None).is_player_setting and not quality.resolve("anno1800", None).is_player_setting
    )


@pytest.mark.parametrize(
    "text",
    ["", "{", "[]", '{"RenderEngine": []}', '{"RenderEngine": {"QualitySetting": "Fast"}}', '{"RenderEngine": {}}'],
)
def test_a_players_engine_ini_that_holds_no_setting_gives_none(text):
    assert quality.player_choice(text) is None
    assert quality.player_choice('{"RenderEngine": {"QualitySetting": "High"}}') == "High"  # no Custom block


def test_levels_that_are_no_finite_number_and_a_preset_that_is_no_name_keep_the_defaults():
    """JSON reads ``Infinity`` and ``NaN``: ``int`` raised OverflowError and ValueError on them, and a list as the
    preset's name raised TypeError, so a hand-edited engine.ini or settings file stopped the view."""
    text = '{"RenderEngine": {"QualitySetting": "Custom", "Custom": {"Shadow": Infinity, "Water": NaN, "Object": 1}}}'
    got = quality.resolve("anno117", None, player_text=text)
    medium = quality.preset("anno117", "Medium")
    assert got.is_player_setting and got.area("Shadow") == medium.area("Shadow") and got.area("Object") == 1
    assert got.area("Water") == medium.area("Water")
    assert quality.resolve("anno117", {"preset": ["High"], "levels": {}}).preset == quality.CUSTOM


def test_a_quality_sets_the_level_of_detail_and_cuts_past_its_draw_distance():
    q = quality.preset("anno117", "Low")
    rules = quality.lod_rules(q)
    assert (rules.bias, rules.min_pixels, rules.far) == (q.lod_bias, q.min_pixels, q.view_distance)
    assert quality.lod_rules(None) == cull.SLodRules()
    proj = np.diag([1.0, 1.0, -1.0, 0.0])
    centres = np.array([[0.0, 0.0, -50.0], [0.0, 0.0, -2000.0]])
    near = cull.SLodRules(bias=1.0, min_pixels=0.0, far=1000.0)
    assert cull.lod_levels(centres, np.full(2, 30.0), np.identity(4), proj, (1000, 1000), near, 5)[1] == -1
    assert (
        cull.lod_levels(
            centres, np.full(2, 30.0), np.identity(4), proj, (1000, 1000), cull.SLodRules(min_pixels=0.0), 5
        )[1]
        >= 0
    )


def test_a_frame_is_made_again_only_for_what_it_was_built_with():
    medium = quality.preset("anno117", "Medium")
    assert not quality.remakes(medium, replace(medium, lod_bias=2.0, render_scale=0.5))
    assert quality.remakes(medium, replace(medium, shadow_size=1024)) and quality.remakes(None, medium)
    assert not quality.remakes(None, None)


def test_a_map_is_uploaded_without_the_top_levels_the_texture_level_drops():
    pytest.importorskip("PySide6")
    from annotoolbox.models.textures.ddsdecode import SDdsInfo
    from annotoolbox.render import gamemaps

    info = SDdsInfo(2048, 1024, 12, 1, "DXT1")
    asked = []
    dds = SimpleNamespace(m_info=info, stored=lambda level, face=0: asked.append(level) or b"")
    small = gamemaps.smaller(dds, 2)
    assert (small.m_info.width_px, small.m_info.height_px, small.m_info.mips) == (512, 256, 10)
    small.stored(0)
    assert asked == [2] and gamemaps.smaller(dds, 0) is dds
    pool = gamemaps.CMapPool(None, 2)  # waiting for its array, the map keeps only the levels it will upload
    asked.clear()
    pool.want("a.dds", dds)
    kept = pool.m_pending["a.dds"]
    assert asked == list(range(2, 12)) and kept.m_info.width_px == 512 and len(kept.m_levels) == 10


@pytest.mark.parametrize(
    ("name", "dropped"), [("Low", 2), ("Medium", 1), ("High", 0), ("VeryHigh", 0), ("UltraHigh", 0)]
)
def test_each_preset_drops_the_levels_of_the_games_texture_rule_from_a_materials_maps(monkeypatch, name, dropped):
    """The one rule both game looks share: the preset's Texture level drops 2, 1 or 0 top levels (``TEXTURE_DROP``)
    from every map the material reads, a map that cannot lose them as far as it can."""
    pytest.importorskip("PySide6")
    from annotoolbox.models.textures.ddsdecode import SDdsInfo
    from annotoolbox.render import gamemaps, shaderview

    sizes = {"big.dds": (2048, 2048, 12), "odd.dds": (300, 300, 9), "one.dds": (1024, 1024, 1)}

    class Dds:
        def __init__(self, data) -> None:
            self.m_info = SDdsInfo(*sizes[data.decode()], 1, "DXT1")

        def cut_short(self) -> str:
            return ""

    fxm = b"\nTexture2D cModelDiffTex {}\n"
    files = SimpleNamespace(exists=lambda path: True, read=lambda path: fxm if path.endswith(".fxm") else path.encode())
    source = object.__new__(shaderview.CShaderSource)
    source.m_files = files
    monkeypatch.setattr(shaderview.ddsdecode, "CDdsFile", Dds)
    monkeypatch.setattr(shaderview.fileresolve, "texture_file", lambda written, exists: written)
    monkeypatch.setattr(shaderview, "material_defaults", lambda text: {})
    preset = quality.preset("anno117", name)
    assert gamemaps.levels_dropped(preset) == dropped == quality.TEXTURE_DROP[quality.preset_levels(name)["Texture"]]
    assert gamemaps.levels_dropped(None) == 0
    for file, (width, height, mips) in sizes.items():
        material = source.material([("Ref", ())], {"cModelDiffTex": file}, dropped_levels=dropped)
        skip = gamemaps.droppable(width, height, mips, dropped)
        got = material.maps["cModelDiffTex"].m_info
        assert (got.width_px, got.mips) == (width >> skip, mips - skip)
    assert source.material([("Ref", ())], {"cModelDiffTex": "big.dds"}).maps["cModelDiffTex"].m_info.width_px == 2048


def test_a_map_the_file_ends_inside_is_left_out_of_a_material_as_a_bad_one(monkeypatch):
    """A GPU upload reads every level whole: a cut-short map of a mod is no map of the material."""
    pytest.importorskip("PySide6")
    from annotoolbox.models.textures.ddsdecode import SDdsInfo
    from annotoolbox.render import shaderview

    class Dds:
        def __init__(self, data) -> None:
            self.m_info = SDdsInfo(8, 8, 1, 1, "DXT1")
            self.m_short = data == b"cut.dds"

        def cut_short(self) -> str:
            return "level 0 of face 0 is cut short" if self.m_short else ""

    fxm = b"\nTexture2D cModelDiffTex {}\nTexture2D cModelNormTex {}\n"
    files = SimpleNamespace(exists=lambda path: True, read=lambda path: fxm if path.endswith(".fxm") else path.encode())
    source = object.__new__(shaderview.CShaderSource)
    source.m_files = files
    monkeypatch.setattr(shaderview.ddsdecode, "CDdsFile", Dds)
    monkeypatch.setattr(shaderview.fileresolve, "texture_file", lambda written, exists: written)
    monkeypatch.setattr(shaderview, "material_defaults", lambda text: {})
    material = source.material([("Ref", ())], {"cModelDiffTex": "cut.dds", "cModelNormTex": "whole.dds"})
    assert list(material.maps) == ["cModelNormTex"]


def test_the_levels_dropped_keep_both_sides_a_multiple_of_four_and_one_level():
    pytest.importorskip("PySide6")
    from annotoolbox.render.gamemaps import droppable

    assert droppable(512, 512, 10, 2) == 2 and droppable(512, 512, 10, 0) == 0  # a small map is cut as a large one
    assert droppable(300, 300, 9, 2) == 0 and droppable(24, 24, 5, 2) == 1  # 150 and 6 are no multiples of 4
    assert droppable(1024, 1024, 1, 2) == 0 and droppable(1024, 1024, 2, 2) == 1  # the last stored level stays
    assert droppable(8192, 8192, 14, 9) == 4  # at most four


def test_the_texture_level_drops_two_one_or_no_levels():
    levels = [quality.derive("anno117", "Custom", {**quality.preset_levels("High"), "Texture": k}) for k in range(3)]
    assert [made.dropped_levels for made in levels] == [2, 1, 0]


def test_the_island_views_maps_lose_the_same_levels():
    pytest.importorskip("PySide6")
    from annotoolbox.islandkit.view.desktoprender import shadow_side
    from annotoolbox.islandkit.view.desktopuploads import shrink

    raw = np.arange(16 * 8 * 4, dtype=np.uint8).reshape(8, 16, 4)
    size, out = shrink(raw.tobytes(), (16, 8), 4, 1)
    assert size == (8, 4) and np.frombuffer(out, np.uint8).reshape(4, 8, 4)[0, 0, 0] == round(raw[:2, :2, 0].mean())
    assert shrink(b"x", (16, 8), 4, 0) == ((16, 8), b"x")
    assert shadow_side(None) == 2048 and shadow_side(quality.preset("anno117", "Low")) == 1024


@pytest.mark.parametrize(
    "game, env, key, column",
    [("anno117", "ANNO117_DIR", "LODBias", 0), ("anno1800", "ANNO1800_DIR", "MinimumObjectSizeInPixels", 1)],
)
def test_an_installed_games_engine_settings_give_its_five_levels(game, env, key, column):
    """Installed: the values ``VANILLA`` stands in with are the game's own (117's bias, 1800's smallest size)."""
    if not os.environ.get(env):
        pytest.skip(f"needs an installed game ({env})")
    from annotoolbox.othergames import installs

    tree = installs.GAMES[game].tree(Path(os.environ[env]))
    if hasattr(tree, "read_text"):  # the archives' tree; 117's files hand out bytes
        text = tree.read_text(quality.SETTINGS_FILE[game])
    else:
        text = tree.read(quality.SETTINGS_FILE[game]).decode("utf-8", "replace")
    levels = quality.game_levels(text)
    assert len(levels) == 5 and [lv[key] for lv in levels] == [row[column] for row in quality.VANILLA[game]]


def test_the_clusters_start_distance_is_the_files_and_vanillas_where_it_has_none():
    records = quality.game_levels("<QualityLevel0><ClusterStartDistance>90</ClusterStartDistance></QualityLevel0>")
    assert quality.cluster_start(records, 0) == 90.0
    assert quality.cluster_start(records, 4) == quality.VANILLA_CLUSTER_START[4]  # the file has no such level
    assert quality.cluster_start(None, -1) == quality.VANILLA_CLUSTER_START[0]  # not read yet; a level off the list
    assert quality.cluster_start(OSError(), 9) == quality.VANILLA_CLUSTER_START[-1]
