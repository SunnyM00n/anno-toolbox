"""The migration steps (``suite.carry.steps``) and the table of kinds (``suite.carry.formats``): each step on a file of the
shape before it, a sample of every older format of every kind, and a byte round-trip of the current one. The write-back
at the load of the settings (``CSettings.load``) is here too."""

from __future__ import annotations

import json

import pytest

from annotoolbox.suite import carry
from annotoolbox.suite import settings as st
from annotoolbox.suite.carry import formats
from annotoolbox.suite.carry.steps import toolboxsettings as steps

SETTINGS = formats.KINDS["settings"]


def _carried(record: dict) -> tuple[dict, int]:
    """``record`` as the settings kind carries it, and the format it was found in."""
    found, _ = carry.flow._format_found(record, SETTINGS)
    return carry.carried(record, SETTINGS, found), found


def test_a_file_of_a_later_format_is_left_as_it_is(tmp_path):
    path = tmp_path / "s.json"
    record = {"format": steps.CURRENT + 3, "look": "windows11", "snap_places": "cell"}
    path.write_text(json.dumps(record), encoding="utf-8")
    doc = carry.open("settings", path)
    assert doc.state == carry.NEWER and doc.data == record


def test_a_bad_format_counts_as_none():
    for bad in ("2", None, True, -1, 1.5):
        assert carry.flow._format_found({"settings_version": bad}, SETTINGS) == (0, False)
        assert carry.flow._format_found({"format": bad}, SETTINGS) == (0, False)


def test_the_argument_is_not_changed():
    record = {"apps": {"islands": {"layout": {}}}, "snap_places": "cell"}
    _carried(record)
    assert record == {"apps": {"islands": {"layout": {}}}, "snap_places": "cell"}


def test_step_0_turns_the_own_window_on_once_and_renames_the_look():
    old = {"view_switches": {"own_window": False, "vsync_off": True}, "look": "windows11"}
    new, _ = _carried(old)
    assert new["format"] == steps.CURRENT
    assert new["view_switches"] == {"own_window": True, "vsync_off": True} and new["look"] == "winui3"
    marked = {"view_switches": {"own_window": False}, "view_switches_version": 1}  # the earlier mark: a choice
    kept, _ = _carried(marked)
    assert kept["view_switches"] == {"own_window": False} and "view_switches_version" not in kept


def test_step_0_leaves_other_looks_and_missing_switches_alone():
    new, _ = _carried({"look": "one of a later version"})
    assert new["look"] == "one of a later version" and "view_switches" not in new


def test_step_1_moves_the_island_editors_values_into_its_app_entry():
    old = {
        "settings_version": 1,
        "brush_falloff": "linear",
        "snap_places": "cell",
        "snap_turns": "quarter",
        "snap_onto_ground": True,
        "layout": {"geometry": "g", "state": "s"},
        "apps": {"shell": {"app": "islands"}},
    }
    new, found = _carried(old)
    assert found == 1 and new["format"] == steps.CURRENT and "settings_version" not in new  # the key is renamed
    assert new["apps"] == {
        "shell": {"app": "islands"},
        "islands": {
            "brush_falloff": "linear",
            "snap_places": "cell",
            "snap_turns": "quarter",
            "snap_onto_ground": True,
            "layout": {"geometry": "g", "state": "s"},
        },
    }
    assert not set(steps.ISLAND_DEFAULTS) & set(new)


def test_step_1_keeps_a_value_already_in_the_entry_and_drops_one_of_another_kind():
    old = {
        "settings_version": 1,
        "snap_places": "cell",
        "snap_turns": 3,
        "apps": {"islands": {"snap_places": "half"}},
    }
    new, _ = _carried(old)
    assert new["apps"]["islands"] == {"snap_places": "half"} and "snap_turns" not in new


def test_step_1_makes_no_entry_when_nothing_is_there_to_move():
    new, _ = _carried({"settings_version": 1, "theme": "dark"})
    assert "apps" not in new


def test_step_1_replaces_an_apps_entry_that_is_not_a_record():
    new, _ = _carried({"settings_version": 1, "snap_onto_ground": True, "apps": {"islands": 5}})
    assert new["apps"] == {"islands": {"snap_onto_ground": True}}


def test_step_3_names_the_models_app_and_keeps_what_its_three_windows_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "detect", dict)
    old = {
        "settings_version": 3,
        "apps": {
            "shell": {"app": "particles", "nav_collapsed": True},
            "shell_single": {"app": "viewer"},
            "viewer": {"game": "anno117", "file": "a.rdm", "layout": {"state": "v"}},
            "objects": {"game": "anno1800", "export_folder": "C:/out"},
            "particles": {"layout": {"state": "p"}},
            "commandpalette": {"recent": ["viewer.file.back", "islands.file.save", 7, "objects.edit.duplicate"]},
            "keys": {"viewer.file.back": ["Alt+Left"], "shell.palette": ["Ctrl+Shift+P"]},
        },
    }
    path = tmp_path / st.SETTINGS_FILE
    path.write_text(json.dumps(old), encoding="utf-8")
    apps = st.CSettings.load(path).apps
    assert apps["shell"] == {"app": "models", "nav_collapsed": True} and apps["shell_single"] == {"app": "models"}
    assert apps["models"] == {"mode": "particles"}  # the front app's mode: the window's, not the app run alone's
    assert apps["viewer"] == old["apps"]["viewer"] and apps["objects"] == old["apps"]["objects"]  # kept as they were
    assert apps["particles"] == old["apps"]["particles"]
    assert apps["commandpalette"]["recent"] == ["models.file.back", "islands.file.save", 7, "models.edit.duplicate"]
    assert apps["keys"] == {"models.file.back": ["Alt+Left"], "shell.palette": ["Ctrl+Shift+P"]}
    again, _ = _carried(json.loads(path.read_text(encoding="utf-8")))
    assert again["apps"]["models"] == {"mode": "particles"}  # a file of this version is not carried again


def test_step_3_leaves_a_file_of_other_apps_and_a_value_already_there_alone():
    kept, _ = _carried({"settings_version": 3, "apps": {"shell": {"app": "islands"}, "models": {"mode": "objects"}}})
    assert kept["apps"] == {"shell": {"app": "islands"}, "models": {"mode": "objects"}}
    won, _ = _carried({"settings_version": 3, "apps": {"shell": {"app": "viewer"}, "models": {"mode": "objects"}}})
    assert won["apps"] == {"shell": {"app": "models"}, "models": {"mode": "objects"}}
    for odd in ({"apps": []}, {"apps": {"shell": 5, "commandpalette": {"recent": "x"}, "keys": 3}}):
        new, _ = _carried({"settings_version": 3, **odd})
        assert new["apps"] == odd["apps"]  # entries that are no records are left as they are


def test_load_writes_a_carried_file_back_once_keeps_the_old_one_and_the_values(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    old = json.dumps({"theme": "dark", "snap_places": "cell", "layout": {"state": "s"}, "look": "windows11"})
    path.write_text(old, encoding="utf-8")
    settings = st.CSettings.load(path)
    assert settings.value("snap_places") == "cell" and settings.value("layout") == {"state": "s"}
    assert settings.look == "winui3" and settings.theme == "dark"
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["format"] == steps.CURRENT and "snap_places" not in written and "layout" not in written
    assert "settings_version" not in written and "unknown_fields" not in written
    assert written["apps"]["islands"] == {"snap_places": "cell", "layout": {"state": "s"}}
    assert sorted(p.name for p in tmp_path.iterdir()) == [path.name, f"{path.name}.v0.bak"]
    assert (tmp_path / f"{path.name}.v0.bak").read_text(encoding="utf-8") == old
    before = path.read_bytes()
    st.CSettings.load(path)
    assert path.read_bytes() == before  # a file of this version is not written at a load


def test_load_writes_no_file_where_there_was_none(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    settings = st.CSettings.load(path)
    assert not path.exists() and settings.format == steps.CURRENT and settings.apps == {}


def test_a_write_back_that_fails_does_not_stop_the_start(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    path.write_text('{"snap_places": "cell"}', encoding="utf-8")

    def full(_self, _path):
        raise OSError("the disk is full")

    monkeypatch.setattr(st.CSettings, "save", full)
    assert st.CSettings.load(path).value("snap_places") == "cell"


def test_a_later_toolboxs_settings_file_is_left_untouched_and_the_settings_run_read_only(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    text = json.dumps({"format": steps.CURRENT + 1, "theme": "dark", "future": {"a": [1]}})
    path.write_text(text, encoding="utf-8")
    settings = st.CSettings.load(path)
    assert settings.theme == "dark" and settings.is_read_only and "newer" in settings.read_only_reason
    settings.theme = "light"
    settings.save(path)  # nothing is written
    assert path.read_text(encoding="utf-8") == text and sorted(p.name for p in tmp_path.iterdir()) == [path.name]


def test_a_damaged_settings_file_that_cannot_be_set_aside_is_read_only_and_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    path.write_text("{cut short", encoding="utf-8")

    def locked(_path):
        raise OSError("locked")

    monkeypatch.setattr(st.carry, "set_aside", locked)
    settings = st.CSettings.load(path)
    assert settings.is_read_only and settings.read_only_reason
    settings.save(path)
    assert path.read_text(encoding="utf-8") == "{cut short"


def test_a_carried_file_that_holds_a_retired_key_loses_it_when_saved(tmp_path):
    path = tmp_path / "a.json"
    path.write_text('{"format": 1, "k": 1, "retired": 5}', encoding="utf-8")
    kind = carry.formats.SKind("two", 2)
    doc = carry.open(kind, path)
    carry.save(path, {"k": doc.data["k"]}, over=doc)
    assert json.loads(path.read_text(encoding="utf-8")) == {"format": 2, "k": 1}
    assert json.loads((tmp_path / "a.json.v1.bak").read_text(encoding="utf-8"))["retired"] == 5


def test_a_settings_file_that_does_not_read_is_set_aside_and_the_defaults_used(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    path.write_text("{cut short", encoding="utf-8")
    settings = st.CSettings.load(path)
    assert settings.format == steps.CURRENT and not path.exists()
    (kept,) = tmp_path.iterdir()
    assert kept.name.startswith(f"{st.SETTINGS_FILE}.unreadable-") and kept.read_text(encoding="utf-8") == "{cut short"


def test_the_island_values_read_their_default_and_take_a_value_into_the_entry():
    settings = st.CSettings()
    assert settings.value("brush_falloff") == "smooth" and settings.value("layout") == {}
    assert settings.value("layout") is not steps.ISLAND_DEFAULTS["layout"]  # a copy: the table is never changed
    assert settings.knows("snap_turns") and not settings.knows("nothing")
    assert settings.accepts("snap_onto_ground", True) and not settings.accepts("snap_places", 3)
    settings.set_value("snap_places", "cell")
    assert settings.apps == {"islands": {"snap_places": "cell"}} and settings.value("snap_places") == "cell"
    settings.apps["islands"] = "broken"  # a file edited by hand
    assert settings.value("snap_places") == "off"
    settings.set_value("snap_onto_ground", True)
    assert settings.apps["islands"] == {"snap_onto_ground": True}


# SYNTHETIC samples, one per kind and older format: they test the flow (a number, a key, a step), not what a Toolbox
# wrote; the files its writers really wrote are in ``samples/`` (``test_carry_samples.py``)
OLD_SAMPLES = {
    "settings": [{"theme": "dark"}, {"settings_version": 1, "theme": "dark"}],
    "project": [{"mod_id": "my-mod", "name": "My mod"}],
    "changeset": [{"game": "anno117", "assets": {}}, {"format": 1, "game": "anno117", "assets": {}}],
    "textedits": [{"game": "anno117", "texts": {}}],
    "slotlinks": [{"links": {"1": 2}}],
    "islandedits": [{"version": 1, "objects": {}}, {"objects": {}}],
    "liverecord": [{"file_key": "a", "widgets": []}],
    "provenance": [{"version": 1, "scene": "s", "links": []}, {"scene": "s", "links": []}],
    "guiedits2070": [{"version": 1, "game": "anno2070", "hidden": []}],
    "archiverecord": [{"archive": "a.rda", "layout": {}}],
    "importmeta": [{"source": "x"}],
    "assetviews": [{"views": []}],
    "previewdefaults": [{"values": {}}],
    "mapguids": [{"My map": 2100000001}],
    "islandguids": [{"guids": {"a": 2100000001}}],
    "converterguids": [{"guids": {"a": 2100000001}}],
    "quirks": [{"kept": []}],
    "samplesets": [{"sets": {}}],
    "builds": [{"builds": {"a.json": "1"}}],
    "items": [{"items": []}],
    "wiring": [{"fields": []}],
    "flashedits": [{"game": "anno2205", "movies": {}}],
    "handover": [{"game": "anno117", "files": []}],
    "layered": [{"game": "anno117", "patch": "p"}],
    "importjournal": [{"source": "x"}],
    "importpending": [["C:/a"]],  # the earlier file was a bare list
    "appsdisabled": [["file:a"]],
    "appsenabled": [["file:a"]],
    "addonparts": [["file:a"]],
    "fieldnames": [{"names": {}}],
    "samples": [{"values": {}}],
    "roadpieces": [{"pieces": {}}],
    "keptmoved": [{}],  # the first marker
}


def test_every_kind_with_a_format_has_a_sample_of_each_older_format():
    for kind in formats.KINDS.values():
        if kind.current is not None:
            assert kind.name in OLD_SAMPLES, f"{kind.name}: a sample of the file an older version wrote is missing"
    assert [kind.name for kind in formats.KINDS.values() if kind.current is None] == ["userlang"]


@pytest.mark.parametrize(
    ("name", "sample"), [(name, sample) for name, samples in OLD_SAMPLES.items() for sample in samples]
)
def test_an_older_file_of_each_kind_is_carried_with_its_data_and_kept_as_a_backup(tmp_path, name, sample):
    kind = formats.KINDS[name]
    path = tmp_path / "file.json"
    old = json.dumps(sample)
    path.write_text(old, encoding="utf-8")
    doc = carry.open(kind, path)
    assert doc.state == carry.CARRIED and doc.data["format"] == kind.current
    assert not kind.legacy_key or kind.legacy_key not in doc.data
    if name not in ("settings", "mapguids"):  # their steps change values; the others only gain the number
        record = sample if isinstance(sample, dict) else {kind.list_key: sample}  # a bare list is read under its key
        assert {key: value for key, value in doc.data.items() if key != "format"} == {
            key: value for key, value in record.items() if key not in ("format", kind.legacy_key)
        }
    carry.save(path, {}, over=doc)
    assert (tmp_path / f"file.json.v{doc.format}.bak").read_text(encoding="utf-8") == old
    assert carry.open(kind, path).state == carry.CURRENT


@pytest.mark.parametrize("name", [name for name, kind in formats.KINDS.items() if kind.current is not None])
def test_a_current_file_of_each_kind_is_read_and_written_back_byte_for_byte(tmp_path, name):
    kind = formats.KINDS[name]
    path = tmp_path / "file.json"
    first = carry.open(kind, path)
    carry.save(path, {"payload": {"b": [1, 2], "a": "ä"}}, over=first, indent=1)
    written = path.read_bytes()
    doc = carry.open(kind, path)
    assert doc.state == carry.CURRENT and doc.format == kind.current
    carry.save(path, doc.data, over=doc, indent=1)
    assert path.read_bytes() == written and not list(tmp_path.glob("*.bak"))


def test_an_earlier_key_of_a_current_kind_is_only_a_rename_of_the_key(tmp_path):
    path = tmp_path / "file.json"
    path.write_text(json.dumps({"version": 1, "scene": "s"}), encoding="utf-8")
    doc = carry.open("provenance", path)
    assert doc.state == carry.CARRIED and doc.data == {"scene": "s", "format": formats.KINDS["provenance"].current}
