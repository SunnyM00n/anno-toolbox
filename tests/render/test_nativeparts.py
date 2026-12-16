"""The native shaders' lookup shared by the island view and the viewer (``render.nativeparts``): one ``CNativeShaders``
per install, a part's shaders found or why not, the viewer's switch."""

from types import SimpleNamespace

import pytest

from annotoolbox.render import nativeparts, nativepartshaders, renderstates


class _Natives:
    def __init__(self, files, compiler, game=None, graphics=None, caches=()) -> None:
        self.files, self.compiler, self.game, self.caches = files, compiler, game, caches


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    nativeparts.forget()
    monkeypatch.setattr(nativeparts.shadernative, "CNativeShaders", _Natives)
    monkeypatch.delenv(nativeparts.VIEWER_ENV, raising=False)
    nativeparts.set_viewer(False)
    yield
    nativeparts.forget()
    nativeparts.set_viewer(False)


def _tree(tmp_path, name: str = "a"):
    return SimpleNamespace(m_folder=str(tmp_path / name))


def test_one_set_of_shaders_is_made_per_install_and_compiler(tmp_path):
    tree, compiler = _tree(tmp_path), SimpleNamespace(m_folder="dxc")
    first = nativeparts.shared(tree, compiler)
    assert nativeparts.shared(_tree(tmp_path), compiler) is first  # another wrapper of the same folder
    assert nativeparts.shared(tree, SimpleNamespace(m_folder="other")) is not first
    assert nativeparts.shared(_tree(tmp_path, "b"), compiler) is not first


def test_a_mod_folders_precompiled_variants_are_a_key_of_their_own(tmp_path):
    tree, compiler, mod = _tree(tmp_path), SimpleNamespace(m_folder="dxc"), _tree(tmp_path, "mod")
    plain, modded = nativeparts.shared(tree, compiler), nativeparts.shared(tree, compiler, mod)
    assert plain is not modded and modded.caches == (mod,) and plain.caches == ()
    assert nativeparts.shared(tree, compiler, tree) is plain  # the install itself is no extra cache


def test_a_session_keeps_the_last_two_installs_only(tmp_path):
    compiler = SimpleNamespace(m_folder="dxc")
    first = nativeparts.shared(_tree(tmp_path, "1"), compiler)
    nativeparts.shared(_tree(tmp_path, "2"), compiler)
    nativeparts.shared(_tree(tmp_path, "3"), compiler)
    assert nativeparts.shared(_tree(tmp_path, "1"), compiler) is not first


def test_a_source_hands_over_its_read_shipped_cache_instead_of_reading_it_again(tmp_path):
    source = SimpleNamespace(m_files="wrapped", m_game="game", m_graphics="graphics")
    got = nativeparts.shared(_tree(tmp_path), SimpleNamespace(m_folder="dxc"), source=source)
    assert (got.files, got.game) == ("wrapped", "game")


def test_the_viewers_switch_is_off_unless_turned_on_and_the_environment_decides_first(monkeypatch):
    assert nativeparts.is_viewer_switched_on(SimpleNamespace(view_switches={})) is False
    assert nativeparts.is_viewer_switched_on(SimpleNamespace(view_switches={nativeparts.VIEWER_SWITCH: True}))
    assert nativeparts.is_viewer_wanted() is False
    nativeparts.set_viewer(True)
    assert nativeparts.is_viewer_wanted() is True
    monkeypatch.setenv(nativeparts.VIEWER_ENV, "0")
    assert nativeparts.is_viewer_wanted() is False
    nativeparts.set_viewer(False)
    monkeypatch.setenv(nativeparts.VIEWER_ENV, "1")
    assert nativeparts.is_viewer_wanted() is True
    monkeypatch.setenv(nativeparts.VIEWER_ENV, "maybe")  # neither 0 nor 1: the switch stands
    assert nativeparts.is_viewer_wanted() is False


def test_a_part_without_natives_asks_nothing_and_one_that_fails_comes_back_as_the_reason(monkeypatch):
    assert nativeparts.found_part(None, "model_standard", {}) is None

    def refuse(natives, stem, values):
        raise KeyError(stem)

    monkeypatch.setattr(nativepartshaders, "part_shaders", refuse)
    got = nativeparts.found_part(object(), "model_standard", {})
    assert isinstance(got, KeyError)
    monkeypatch.setattr(nativepartshaders, "transparent_shaders", lambda natives, stem, values, stages: ("t", stages))
    assert nativeparts.found_part(object(), "model_glass", {}, "stages") == ("t", "stages")


def test_a_cut_out_volume_is_found_unless_switched_off_and_a_failure_is_its_reason(monkeypatch):
    assert nativeparts.found_cutout(None, object(), {}) is None
    monkeypatch.setenv(nativepartshaders.CUTOUT_ENV, "0")
    assert nativeparts.found_cutout(object(), object(), {}) is None
    monkeypatch.delenv(nativepartshaders.CUTOUT_ENV)
    got = nativeparts.found_cutout(object(), SimpleNamespace(), {})  # no ``own_stage``: the current path draws it
    assert isinstance(got, AttributeError)


def test_the_island_views_shaders_are_none_where_no_phase_draws_natively(monkeypatch):
    from annotoolbox.render import objectsnative, terrainnative

    for module in (terrainnative, objectsnative):
        monkeypatch.setattr(module, "is_enabled", lambda: False)
    for name in ("pagesnative", "bakenative", "waternative", "oceannative", "copiesnative", "inlandnative",
                 "shadingnative", "postnative"):  # fmt: skip
        module = __import__(f"annotoolbox.render.{name}", fromlist=["is_enabled"])
        monkeypatch.setattr(module, "is_enabled", lambda: False)
    assert nativeparts.native_shaders(object(), SimpleNamespace(m_folder="dxc")) is None


def test_a_native_parts_states_follow_its_prepass_and_its_transparent_technique():
    plain = nativepartshaders.SNativeStages((), False, True)
    assert nativeparts.part_states(plain) == {"main": renderstates.GBUFFER_STATE, "prepass": nativeparts.DEPTH_ONLY,
                                              "shadow": renderstates.GBUFFER_STATE}  # fmt: skip
    cut_out = nativepartshaders.SNativeStages((), True, True)  # its prepass lays the depth: the main pass tests for it
    state = nativeparts.main_state(cut_out)
    assert state.depth_equal and not state.depth_write
    assert nativeparts.DEPTH_ONLY.color is False
