"""What opening a save does, with no window: the read with its summary and values, a save whose values do not read, the
sessions added to the summary, the mods missing and a form field's label."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from tests.saveedit.saveeditfakes import damaged_117, fake_save117

from annotoolbox.infra.i18n import tr
from annotoolbox.saveedit import container, edits, needed, saveopen
from annotoolbox.saveedit.records import CSummary, SSection


def test_a_save_is_read_with_its_summary_and_values_and_the_steps_are_announced(tmp_path):
    steps = []
    save, found, fields = saveopen.read_save(fake_save117(tmp_path / "a.a8s"), "anno117", lambda: steps.append(1))
    assert save.game == "anno117" and found.m_game == "anno117" and fields
    assert len(steps) == 2  # between the reads: where a stopped read ends


def test_a_step_that_stops_the_read_ends_it_before_the_summary(tmp_path):
    class Stopped(Exception):
        pass

    def stop() -> None:
        raise Stopped

    with pytest.raises(Stopped):
        saveopen.read_save(fake_save117(tmp_path / "a.a8s"), "anno117", stop)


def test_a_file_that_is_no_save_opens_read_only_with_the_reason_as_a_note(tmp_path):
    (tmp_path / "bad.a8s").write_bytes(b"not a save")
    _save, found, fields = saveopen.read_save(tmp_path / "bad.a8s", "anno117", lambda: None)
    assert fields == [] and "saves.values_not_read" in [text for text, _places in found.m_notes]
    assert "meta.a7s" in dict(found.m_notes[-1][1])["error"]


def test_a_save_whose_values_do_not_read_is_read_only_with_a_note(tmp_path):
    save = container.open_file(damaged_117(tmp_path / "damaged.a8s"), "anno117")
    found = CSummary("anno117")
    assert saveopen.fields_or_note(save, found) == []
    assert [text for text, _places in found.m_notes] == ["saves.values_not_read"]
    assert found.m_notes[0][1]["error"]


def test_the_sessions_come_before_the_last_section_and_a_failed_read_is_a_note():
    found = CSummary("anno117", [SSection("a"), SSection("b")])
    saveopen.add_sessions(found, SSection("sessions"))
    assert [section.title for section in found.m_sections] == ["a", "sessions", "b"]
    saveopen.add_sessions(found, None)
    assert len(found.m_sections) == 3 and not found.m_notes
    saveopen.add_sessions(found, OSError("gone"))
    assert len(found.m_sections) == 3 and found.m_notes == [("saves.sessions_islands_not_read", {"error": "gone"})]


def test_only_the_mods_that_are_not_installed_as_made_count_as_missing():
    needs = [
        needed.SNeed("a", "1", needed.INSTALLED),
        needed.SNeed("b", "1", needed.OTHER),
        needed.SNeed("c", "1", needed.MISSING),
    ]
    assert saveopen.missing_count(needs) == 2 and saveopen.missing_count([]) == 0


def test_a_fields_label_names_what_it_is_about_once_the_names_are_read():
    plain = edits.SField("name", "saves.name", "text", "x")
    who = edits.SField("money:1", "saves.money_of", "int", 5, who="player {0}", named=(7,))
    assert saveopen.form_label(plain, None) == tr(plain.label)
    names = SimpleNamespace(asset=lambda guid: "Tester", ware=lambda tag: tag)
    assert saveopen.form_label(who, names) == tr(who.label, who="player Tester (7)")
    assert saveopen.form_label(who, None) == tr(who.label, who="player 7")
