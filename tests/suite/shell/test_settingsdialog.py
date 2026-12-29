"""The settings window (``suite/shell/settingsdialog.py``): its pages, and that each value comes back as it was set."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QLabel

from annotoolbox.infra import buildcache
from annotoolbox.infra.i18n import tr
from annotoolbox.render import rhiview
from annotoolbox.suite.apps.extspecs import SSettingsRows
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import settingsdialog


@pytest.fixture(autouse=True)
def _own_cache_folder(tmp_path, monkeypatch):
    """The Storage page sizes the cache folders: a folder of the test's own, never the user's."""
    monkeypatch.setenv(buildcache.CACHE_ENV_VAR, str(tmp_path / "cache"))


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
    from annotoolbox.suite.look import theme

    monkeypatch.setattr(theme, "looks", lambda: (theme.TOOLBOX,))
    alone = make(tmp_path, look=theme.WINUI3, backdrop=False)
    assert alone.m_look.parent() is None  # not on the page: there is nothing to choose
    assert alone.m_acrylic.parent() is None
    assert alone.values()["look"] == theme.WINUI3 and alone.values()["backdrop"] is False  # kept as they are
    assert alone.values()["acrylic"] is False
    monkeypatch.setattr(theme, "looks", lambda: (theme.TOOLBOX, theme.WINUI3))
    both = make(tmp_path)
    assert both.m_look.parent() is not None and both.values()["look"] == theme.TOOLBOX
    assert [both.m_look.itemText(at) for at in range(both.m_look.count())] == ["Toolbox", "WinUI 3"]
    assert not both.m_backdrop.isEnabled() and not both.m_acrylic.isEnabled()  # the materials are the WinUI 3 look's
    both.m_look.setCurrentIndex(both.m_look.findData(theme.WINUI3))
    both.m_backdrop.setChecked(False)
    assert both.m_backdrop.isEnabled() and both.m_acrylic.isEnabled()
    assert not both.m_acrylic.isChecked()  # a trial: off until a person turns it on
    both.m_acrylic.setChecked(True)
    assert both.values()["look"] == theme.WINUI3 and both.values()["backdrop"] is False
    assert both.values()["acrylic"] is True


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


# the page: each change applies at once


ISLANDS = SSettingsRows(
    (("snap_places", "islands.menu.snap_places", {"off": "Off", "cell": "Cell"}),),
    (("view_switches", {"shadows": ("islands.perf_shadows", "islands.tip.perf_shadows")}),),
    key="islands",
    title="settings.page.island_editor",
)


def page_of(tmp_path, **fields):
    settings = CSettings(workspace=str(tmp_path), **fields)
    page = settingsdialog.CSettingsPage(settings, rows=(ISLANDS,))
    said = []
    page.changed.connect(said.append)
    return settings, page, said


def test_a_change_on_the_page_is_written_and_followed_at_once_without_a_save(qt, tmp_path, monkeypatch):
    from annotoolbox.suite.look import theme

    sizes = []
    monkeypatch.setattr(theme, "apply_size", sizes.append)
    settings, page, said = page_of(tmp_path)
    page.m_check_updates.setChecked(False)
    assert settings.check_updates is False and said[-1] == {"check_updates": False}
    page.m_theme.setCurrentIndex(page.m_theme.findData("dark"))
    assert settings.theme == "dark" and said[-1] == {"theme": "dark"}
    page.m_size.setCurrentIndex(page.m_size.findData(130))
    assert settings.interface_size == 130 and sizes == [130]  # the running program follows
    page.m_choices["snap_places"].setCurrentIndex(page.m_choices["snap_places"].findData("cell"))
    assert settings.value("snap_places") == "cell"
    page.m_switches["view_switches"]["shadows"].setChecked(False)
    assert settings.value("view_switches")["shadows"] is False


def test_a_folder_set_on_the_page_applies_when_the_field_is_left_and_the_workspace_is_never_empty(qt, tmp_path):
    settings, page, said = page_of(tmp_path)
    page.m_edits["mods"].setText(str(tmp_path / "mods"))
    assert settings.mods != str(tmp_path / "mods")  # typing alone writes nothing
    page.m_edits["mods"].editingFinished.emit()
    assert settings.mods == str(tmp_path / "mods") and said[-1] == {"mods": str(tmp_path / "mods")}
    page.m_edits["workspace"].setText("  ")
    page.m_edits["workspace"].editingFinished.emit()
    assert Path(settings.workspace).is_absolute() and page.m_edits["workspace"].text() == settings.workspace


def test_a_game_row_on_the_page_shares_home_rows_and_the_one_game_order(qt, tmp_path):
    from annotoolbox.othergames import installs
    from annotoolbox.suite.shell import folderrow

    settings, page, said = page_of(tmp_path)
    assert isinstance(page.m_games, folderrow.CGameFolders)
    assert list(page.m_games.m_rows) == list(installs.GAMES)
    assert [key for key, _ in settingsdialog.FOLDERS if key in installs.GAMES] == list(installs.GAMES)
    page.m_games.m_rows["anno1404"].m_edit.setText("X:/1404")
    page.m_games.m_rows["anno1404"].m_edit.editingFinished.emit()
    assert settings.anno1404 == "X:/1404" and said[-1] == {"anno1404": "X:/1404"}
    assert page.m_games.m_rows["anno1404"].m_state.text() == tr("settings.folder_not_found")


def test_a_setting_read_at_the_start_says_so_under_its_control_once_changed(qt, tmp_path):
    settings, page, _said = page_of(tmp_path)
    note = page.m_notes["language"]
    assert note.isHidden() and note.text() == tr("settings.restart_needed")
    page.m_language.setCurrentIndex(page.m_language.findData("de"))
    assert not note.isHidden() and settings.language == "de"
    assert page.m_notes["renderer"].isHidden() and page.m_notes["hardware"].isHidden()
    page.m_hardware.setChecked(not page.m_hardware.isChecked())
    assert not page.m_notes["hardware"].isHidden()


def test_a_hint_is_a_caption_under_its_control_not_a_row_of_its_own(qt, tmp_path):
    from PySide6.QtWidgets import QFormLayout

    _settings, page, _said = page_of(tmp_path)
    form = page.m_tabs.widget(0).layout().itemAt(0).widget().layout()  # the tab's holder, then its page
    assert isinstance(form, QFormLayout)
    for row in range(form.rowCount()):
        label, field = (
            form.itemAt(row, QFormLayout.ItemRole.LabelRole),
            form.itemAt(row, QFormLayout.ItemRole.FieldRole),
        )
        assert field is not None and (label is not None or row > 0)  # no field-less hint rows
    cell = page.m_language.parentWidget()
    assert tr("islands.tip.language_apps_windows_change_applies") in [c.text() for c in cell.findChildren(QLabel)]


def test_the_page_is_not_a_dialog_and_a_dialog_applies_nothing_until_it_is_saved(qt, tmp_path):
    from PySide6.QtWidgets import QDialog

    settings, page, said = page_of(tmp_path)
    assert not isinstance(page, QDialog) and not page.isModal()
    dialog = settingsdialog.CSettingsDialog(settings, rows=(ISLANDS,))
    dialog.m_check_updates.setChecked(False)
    assert settings.check_updates is True and dialog.values()["check_updates"] is False
    assert dialog.m_games.m_find.isHidden()  # no search for games before the person saves


def test_the_shell_shows_the_page_beside_the_rail_and_saves_each_change(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QDialog

    from annotoolbox.suite.apps.extspecs import SAppSpec
    from annotoolbox.suite.shell import navrail, shell

    path = tmp_path / "settings.json"
    settings = CSettings(workspace=str(tmp_path / "ws"))
    settings.save(path)
    spec = SAppSpec("islands", "Islands", "app_islands", "", lambda _s: QLabel(), settings=lambda: ISLANDS)
    window = shell.CSuiteWindow([spec], settings, path)
    monkeypatch.setattr(QDialog, "exec", lambda self: pytest.fail("the settings must not open a modal window"))
    window.m_rail.settings.trigger()
    page = window.m_stack.currentWidget()
    assert page is window.m_own_windows[navrail.SETTINGS] and window.m_rail.settings.isChecked()
    page.m_check_updates.setChecked(False)
    assert CSettings.load(path).check_updates is False  # on disk without a Save
    window.show_app("islands")
    assert not window.m_rail.settings.isChecked() and window.m_current == "islands"
    window.m_rail.settings.trigger()
    assert window.m_own_windows[navrail.SETTINGS].page_key() == "islands"  # the front app's tab
    window.close()


def test_a_settings_file_of_a_released_version_still_loads_and_shows_on_the_page(qt, tmp_path, monkeypatch):
    import json

    from annotoolbox.suite import settings as st

    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    path.write_text(
        json.dumps({"theme": "dark", "snap_places": "cell", "look": "windows11", "workspace": str(tmp_path)}),
        encoding="utf-8",
    )  # the shape of the file before the carry steps: no format, a value of the island editor at the top
    settings = CSettings.load(path)
    page = settingsdialog.CSettingsPage(settings, rows=(ISLANDS,))
    assert page.m_theme.currentData() == "dark" and page.m_choices["snap_places"].currentData() == "cell"
    page.m_check_updates.setChecked(False)
    settings.save(path)
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["check_updates"] is False and written["theme"] == "dark" and written["format"] >= 1
    assert CSettings.load(path).apps["islands"]["snap_places"] == "cell"
