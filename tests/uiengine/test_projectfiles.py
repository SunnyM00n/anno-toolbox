"""The uiengine's project files go through the safe reader and writer: a file that does not read is never saved over
(full audit FA-238)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from annotoolbox.suite import carry
from annotoolbox.uiengine import items, previewdefaults, provenance, quirks, wiring
from annotoolbox.uiengine.builds import CBuilds
from annotoolbox.uiengine.samplesets import CSampleSets

BAD = "{not json"


def _builds(path: Path):
    record = CBuilds.load(path)
    record.record("a", "1")
    return record


def _sets(path: Path):
    sets = CSampleSets.load(path)
    sets.m_sets["x"] = {"k": 1}
    return sets


def _own(path: Path):
    model = wiring.COwnModel.load(path)
    model.declare(wiring.SOwnField("Mood"))
    return model


def _kept(path: Path):
    kept = quirks.CKept.load(path)
    kept.m_decisions.append(quirks.SDecision("r", "n", "why", "2026-12-25"))
    return kept


def _catalogue(path: Path):
    return items.CCatalogue.load(path)


@pytest.mark.parametrize("make", [_builds, _sets, _own, _kept, _catalogue])
def test_damaged_file_is_not_saved_over(tmp_path: Path, make) -> None:
    path = tmp_path / "file.json"
    path.write_text(BAD, encoding="utf-8")
    model = make(path)
    with pytest.raises(carry.CProjectFileError):
        model.save(path)
    assert path.read_text(encoding="utf-8") == BAD


@pytest.mark.parametrize("make", [_builds, _sets, _own, _kept, _catalogue])
def test_file_changed_since_the_read_is_not_saved_over(tmp_path: Path, make) -> None:
    path = tmp_path / "file.json"
    path.write_text(BAD, encoding="utf-8")
    model = make(path)
    path.write_text("[1]", encoding="utf-8")  # someone else's change since the read
    with pytest.raises(carry.CProjectFileError):
        model.save(path)
    assert path.read_text(encoding="utf-8") == "[1]"


def test_a_key_the_data_does_not_hold_does_not_ride_along_into_a_save(tmp_path: Path) -> None:
    path = tmp_path / "builds.json"
    path.write_text(json.dumps({"builds": {"b": "2"}, "retired": 7}), encoding="utf-8")
    record = _builds(path)
    record.save(path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["builds"] == {"a": "1", "b": "2"} and "retired" not in saved and saved["format"] == 1
    assert (tmp_path / "builds.json.v0.bak").is_file()


def test_provenance_sets_a_damaged_sidecar_aside(tmp_path: Path) -> None:
    sidecar = provenance.sidecar_path(tmp_path, "s")
    sidecar.write_text(BAD, encoding="utf-8")
    provenance.save(provenance.CLinks("s"), tmp_path)
    assert json.loads(sidecar.read_text(encoding="utf-8"))["format"] == provenance.VERSION
    assert [p.read_text(encoding="utf-8") for p in tmp_path.glob("*.unreadable-*")] == [BAD]


def test_provenance_reads_a_sidecar_that_still_has_the_earlier_version_key(tmp_path: Path) -> None:
    sidecar = provenance.sidecar_path(tmp_path, "s")
    row = {"instance": "i", "source": "k", "file": "f", "node": "n", "grade": "F"}
    sidecar.write_text(json.dumps({"version": 1, "scene": "s", "links": [row]}), encoding="utf-8")
    assert provenance.load(tmp_path, "s").source_of("i").node == "n"
    provenance.save(provenance.load(tmp_path, "s"), tmp_path)
    assert json.loads(sidecar.read_text(encoding="utf-8")).keys() == {"format", "scene", "links"}
    assert (tmp_path / "s.provenance.json.v1.bak").is_file()  # the number the old key held


def test_provenance_refuses_a_newer_sidecar(tmp_path: Path) -> None:
    sidecar = provenance.sidecar_path(tmp_path, "s")
    text = json.dumps({"format": provenance.VERSION + 1})
    sidecar.write_text(text, encoding="utf-8")
    with pytest.raises(carry.CProjectFileError):
        provenance.save(provenance.CLinks("s"), tmp_path)
    assert sidecar.read_text(encoding="utf-8") == text


def test_preview_file_damaged_is_not_saved_over_or_deleted(tmp_path: Path) -> None:
    path = tmp_path / "preview.json"
    path.write_text(BAD, encoding="utf-8")
    store = previewdefaults.CStore({}, "g", path)
    with pytest.raises(carry.CProjectFileError):
        store.save()
    store.keep_in_project(False)
    assert path.read_text(encoding="utf-8") == BAD


def test_preview_store_tells_a_refused_save_and_keeps_the_values(tmp_path: Path) -> None:
    path = tmp_path / "preview.json"
    path.write_text(BAD, encoding="utf-8")
    store = previewdefaults.CStore({}, "g", path)
    told: list[str] = []
    store.m_on_refused = told.append
    store.set("language", "de")  # said, not raised
    assert len(told) == 1 and store.m_defaults.language == "de"
    assert path.read_text(encoding="utf-8") == BAD


# a file in the shape of the earlier, number-less format (format 0) and one that is JSON but not our shape
_OLDER = {
    "builds": {"builds": {"b": "2"}},
    "sets": {"sets": {"s": {"k": 1}}},
    "wiring": {"fields": [{"name": "Old"}]},
    "quirks": {"kept": [{"row": "r0", "node": "n0", "reason": "why", "date": "2026-01-01"}]},
}
_LOADERS = {
    "builds": (CBuilds.load, _builds, lambda m: m.m_builds),
    "sets": (CSampleSets.load, _sets, lambda m: m.m_sets),
    "wiring": (wiring.COwnModel.load, _own, lambda m: sorted(m.m_fields)),
    "quirks": (quirks.CKept.load, _kept, lambda m: [d.row for d in m.m_decisions]),
}


@pytest.mark.parametrize("name", list(_LOADERS))
def test_a_missing_file_loads_empty_and_is_made_by_the_save(tmp_path: Path, name: str) -> None:
    load, make, _read = _LOADERS[name]
    path = tmp_path / "new" / "file.json"
    make(path).save(path)
    assert json.loads(path.read_text(encoding="utf-8"))["format"] == 1
    assert not list(path.parent.glob("*.bak"))


@pytest.mark.parametrize("name", list(_LOADERS))
def test_an_older_file_is_carried_with_its_content_and_a_backup(tmp_path: Path, name: str) -> None:
    load, make, read = _LOADERS[name]
    path = tmp_path / "file.json"
    text = json.dumps(_OLDER[name])
    path.write_text(text, encoding="utf-8")
    model = load(path)
    assert read(model)  # what the old file held is there
    model.save(path)
    assert json.loads(path.read_text(encoding="utf-8"))["format"] == 1
    (backup,) = tmp_path.glob("file.json.v0.bak")
    assert backup.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("name", list(_LOADERS))
def test_json_of_the_wrong_shape_is_not_taken_for_empty(tmp_path: Path, name: str) -> None:
    load, _make, _read = _LOADERS[name]
    path = tmp_path / "file.json"
    text = json.dumps({"format": 1, "builds": 7, "sets": 7, "fields": 7, "kept": 7, "items": 7})
    path.write_text(text, encoding="utf-8")
    with pytest.raises(carry.CProjectFileError):
        load(path).save(path)
    assert path.read_text(encoding="utf-8") == text


def test_the_item_catalogue_older_missing_and_wrong_shape(tmp_path: Path) -> None:
    path = tmp_path / "items.json"
    items.CCatalogue.load(path).save(path)  # missing: made
    assert json.loads(path.read_text(encoding="utf-8")) == {"format": 1, "items": []}
    path.write_text(json.dumps({"items": []}), encoding="utf-8")  # older: no number
    items.CCatalogue.load(path).save(path)
    assert (tmp_path / "items.json.v0.bak").is_file()
    wrong = json.dumps({"format": 1, "items": 7})
    path.write_text(wrong, encoding="utf-8")
    with pytest.raises(carry.CProjectFileError):
        items.CCatalogue.load(path).save(path)
    assert path.read_text(encoding="utf-8") == wrong


def test_the_preview_file_missing_older_and_wrong_shape(tmp_path: Path) -> None:
    path = tmp_path / "preview.json"
    store = previewdefaults.CStore({}, "g", path)
    store.set("language", "de")
    store.keep_in_project(True)  # missing: the first save makes it
    assert json.loads(path.read_text(encoding="utf-8"))["values"] == {"language": "de"}
    path.write_text(json.dumps({"values": {"language": "fr"}}), encoding="utf-8")  # older: no number
    older = previewdefaults.CStore({}, "g", path)
    assert older.load().language == "fr"
    older.set("language", "it")
    assert (tmp_path / "preview.json.v0.bak").is_file()
    wrong = json.dumps({"format": 1, "values": 7})
    path.write_text(wrong, encoding="utf-8")
    broken = previewdefaults.CStore({}, "g", path)
    broken.load()
    with pytest.raises(carry.CProjectFileError):
        broken.save()
    assert path.read_text(encoding="utf-8") == wrong


def test_provenance_missing_and_wrong_shape(tmp_path: Path) -> None:
    sidecar = provenance.sidecar_path(tmp_path, "s")
    assert provenance.load(tmp_path, "s").source_of("i") is None  # missing: empty
    provenance.save(provenance.CLinks("s"), tmp_path)
    assert json.loads(sidecar.read_text(encoding="utf-8"))["format"] == provenance.VERSION
    wrong = json.dumps({"format": provenance.VERSION, "scene": "s", "links": 7})
    sidecar.write_text(wrong, encoding="utf-8")
    provenance.load(tmp_path, "s")
    provenance.save(provenance.CLinks("s"), tmp_path)  # set aside, never lost
    assert [p.read_text(encoding="utf-8") for p in tmp_path.glob("*.unreadable-*")] == [wrong]
