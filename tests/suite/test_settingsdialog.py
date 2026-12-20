"""The settings window (``suite/settingsdialog.py``): its pages, and that each value comes back as it was set."""

from __future__ import annotations

from pathlib import Path

from annotoolbox.infra.i18n import tr
from annotoolbox.render import rhiview
from annotoolbox.suite import settingsdialog
from annotoolbox.suite.extspecs import SSettingsRows
from annotoolbox.suite.settings import CSettings


def make(tmp_path, **fields):
    return settingsdialog.CSettingsDialog(CSettings(workspace=str(tmp_path), **fields))


def tab_names(dialog) -> list[str]:
    return [dialog.m_tabs.tabText(k) for k in range(dialog.m_tabs.count())]


def test_the_pages_are_general_games_rendering_and_storage(qt, tmp_path):
    dialog = make(tmp_path)
    pages = ("settings.page.general", "settings.page.games", "settings.page.rendering", "settings.page.storage")
    assert tab_names(dialog) == [tr(page) for page in pages]


def test_an_empty_workspace_is_never_saved(qt, tmp_path):
    dialog = make(tmp_path)
    for typed in ("", "  "):
        dialog.m_edits["workspace"].setText(typed)
        assert Path(dialog.values()["workspace"]).is_absolute()
    dialog.m_edits["workspace"].setText(str(tmp_path / "mine"))
    assert dialog.values()["workspace"] == str(tmp_path / "mine")


def test_values_round_trip_the_general_and_rendering_settings(qt, tmp_path):
    dialog = make(tmp_path, check_updates=False, hardware=False, native_shaders=False, theme="dark", renderer="")
    values = dialog.values()
    assert values["check_updates"] is False and values["hardware"] is False and values["theme"] == "dark"
    assert values["native_shaders"] is False and values["renderer"] == ""
    dialog.m_check_updates.setChecked(True)
    dialog.m_hardware.setChecked(True)
    assert dialog.values()["check_updates"] is True and dialog.values()["hardware"] is True


def test_the_renderer_lists_only_what_the_machine_offers(qt, tmp_path, monkeypatch):
    monkeypatch.setattr(rhiview, "offered", lambda: ["gl", "vulkan"])
    dialog = make(tmp_path)
    assert [dialog.m_renderer.itemData(k) for k in range(dialog.m_renderer.count())] == ["", "gl", "vulkan"]
    dialog.m_renderer.setCurrentIndex(dialog.m_renderer.findData("vulkan"))
    assert dialog.values()["renderer"] == "vulkan"


def test_a_renderer_the_machine_lacks_is_kept_not_dropped(qt, tmp_path, monkeypatch):
    monkeypatch.setattr(rhiview, "offered", lambda: ["gl"])
    assert make(tmp_path, renderer="d3d12").values()["renderer"] == "d3d12"


def test_the_apps_rows_make_a_page_and_keep_the_other_switches(qt, tmp_path):
    rows = SSettingsRows(
        (("snap_places", "islands.menu.snap_places", {"off": "Off", "cell": "Cell"}),),
        (("view_switches", {"shadows": ("islands.perf_shadows", "islands.tip.perf_shadows")}),),
        key="islands",
        title="settings.page.island_editor",
    )
    settings = CSettings(workspace=str(tmp_path), view_switches={"waves": False, "shadows": True})
    dialog = settingsdialog.CSettingsDialog(settings, rows=(rows,))
    assert tab_names(dialog)[-2:] == [tr("settings.page.island_editor"), tr("settings.page.storage")]
    dialog.m_switches["view_switches"]["shadows"].setChecked(False)
    values = dialog.values()
    assert values["view_switches"] == {"waves": False, "shadows": False} and values["snap_places"] == "off"


def test_each_app_with_rows_has_a_page_and_the_window_opens_on_the_one_asked_for(qt, tmp_path):
    islands = SSettingsRows((("snap_places", "islands.menu.snap_places", {"off": "Off"}),), key="islands",
                            title="settings.page.island_editor", choices_title="islands.settings.new_island_start")  # fmt: skip
    other = SSettingsRows((("brush_falloff", "islands.menu.brush_falloff", {"smooth": "Smooth"}),), key="other",
                          title="common.viewer")  # fmt: skip
    empty = SSettingsRows(key="none", title="common.mods")  # an app without rows gets no page
    settings = CSettings(workspace=str(tmp_path))
    dialog = settingsdialog.CSettingsDialog(settings, rows=(islands, other, empty), current="other")
    own = (settingsdialog.GENERAL, settingsdialog.GAMES, settingsdialog.RENDERING)
    assert list(dialog.m_pages) == [*own, "islands", "other", settingsdialog.STORAGE]
    assert tab_names(dialog)[3:5] == [tr("settings.page.island_editor"), tr("common.viewer")]
    assert dialog.page_key() == "other"  # the front app's page
    assert not dialog.show_page("viewer") and dialog.page_key() == "other"  # an app without a page: nothing moves
    assert dialog.show_page("islands") and dialog.page_key() == "islands"
    assert (
        settingsdialog.CSettingsDialog(settings, rows=(islands,), current="mods").page_key() == settingsdialog.GENERAL
    )
    assert {"snap_places", "brush_falloff"} <= set(dialog.values())  # every page's values come back together


def test_the_look_is_offered_only_where_the_system_has_a_second_one(qt, tmp_path, monkeypatch):
    from annotoolbox.suite import theme

    monkeypatch.setattr(theme, "looks", lambda: (theme.TOOLBOX,))
    alone = make(tmp_path, look=theme.WINDOWS11, backdrop=False)
    assert alone.m_look.parent() is None  # not on the page: there is nothing to choose
    assert alone.values()["look"] == theme.WINDOWS11 and alone.values()["backdrop"] is False  # kept as they are
    monkeypatch.setattr(theme, "looks", lambda: (theme.TOOLBOX, theme.WINDOWS11))
    both = make(tmp_path)
    assert both.m_look.parent() is not None and both.values()["look"] == theme.TOOLBOX
    assert not both.m_backdrop.isEnabled()  # the backdrop is the Windows 11 look's
    both.m_look.setCurrentIndex(both.m_look.findData(theme.WINDOWS11))
    both.m_backdrop.setChecked(False)
    assert both.m_backdrop.isEnabled()
    assert both.values()["look"] == theme.WINDOWS11 and both.values()["backdrop"] is False


def test_a_switch_not_set_shows_its_own_default(qt, tmp_path):
    texts = {"shadows": ("islands.perf_shadows", "islands.tip.perf_shadows"),
             "cloud_cache": ("islands.perf_cloud_cache", "islands.tip.perf_cloud_cache", False)}  # fmt: skip
    dialog = settingsdialog.CSettingsDialog(
        CSettings(workspace=str(tmp_path)), rows=(SSettingsRows((), (("view_switches", texts),)),)
    )
    boxes = dialog.m_switches["view_switches"]
    assert boxes["shadows"].isChecked() and not boxes["cloud_cache"].isChecked()


def test_the_games_limit_still_applies(qt, tmp_path):
    dialog = settingsdialog.CSettingsDialog(CSettings(workspace=str(tmp_path)), games=("anno117",))
    assert set(dialog.m_edits) == {"anno117", "workspace", "mods1800"}


def test_the_texture_folder_is_asked_for_with_2070_and_comes_back(qt, tmp_path):
    dialog = settingsdialog.CSettingsDialog(
        CSettings(workspace=str(tmp_path), texture_intake="D:/textures"), games=("anno2070",)
    )
    assert dialog.values()["texture_intake"] == "D:/textures"
