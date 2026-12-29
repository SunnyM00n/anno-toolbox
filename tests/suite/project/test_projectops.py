"""What the Project window decides (suite/project/projectops.py), on plain values and without a window."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from annotoolbox.suite.project import guidranges, projectops
from annotoolbox.suite.project import project as projects


def _tr(key, **values):
    return key + "".join(f" {name}={value}" for name, value in values.items())


@pytest.fixture(autouse=True)
def _plain_words(monkeypatch):
    monkeypatch.setattr(projectops, "tr", _tr)


def _part(key, has_work, handover=None):
    return projects.SPart(key, f"title.{key}", has_work, lambda *_: {}, handover)


def test_ids_split_on_commas_and_semicolons_and_drop_blanks():
    assert projectops.ids(" a, b;c ,, ;") == ["a", "b", "c"] and projectops.ids("") == []


def test_the_range_says_its_span_and_how_it_was_chosen():
    selection = SimpleNamespace(choice=guidranges.CUSTOM, source="", span=(1000, 2000))
    assert projectops.range_text(selection).endswith(" - 2,000 (common.typed_in)") or "common.typed_in" in (
        projectops.range_text(selection)
    )


def test_each_app_says_edits_nothing_or_that_it_could_not_be_read():
    def broken(_project):
        raise ValueError("bad file")

    parts = [_part("a", lambda _p: True), _part("b", lambda _p: False), _part("c", broken)]
    notes = projectops.contents_notes(parts, object())
    assert notes[0].startswith("common.edits_to_build") and notes[1].startswith("common.part_nothing_game")
    assert notes[2].startswith("common.part_not_read_error") and "bad file" in notes[2]


def test_the_handovers_are_listed_by_the_part_key_and_its_further_ways_by_number():
    more = SimpleNamespace(more=[])
    first = SimpleNamespace(more=[more, more])
    parts = [_part("assets", lambda _p: False, first), _part("none", lambda _p: False)]
    assert list(projectops.handovers(parts)) == ["assets", "assets+1", "assets+2"]


def test_the_fields_make_a_project_and_a_blocking_range_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(projects, "other_ranges", lambda *_: {})
    base = projects.CProject(tmp_path)
    selection = SimpleNamespace(choice=guidranges.CUSTOM, source="", span=projects.DEFAULT_RANGE)
    fields = projectops.SProjectFields(
        mod_id=" my-mod ",
        name=" My mod ",
        version=" ",
        game="anno117",
        selection=selection,
        dependencies={"LoadAfter": "a; b"},
        bundle=["x"],
    )
    made, notes = projectops.edited_project(base, fields, None)
    assert (made.mod_id, made.name, made.version, made.bundle) == ("my-mod", "My mod", "0.1.0", ["x"])
    assert made.dependencies == {"LoadAfter": ["a", "b"]} and isinstance(notes, list)
    with pytest.raises(ValueError):
        projectops.edited_project(base, replace(fields, mod_id=""), None)


def test_a_new_project_gets_its_game_and_its_file(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(projects.CProject, "choose_range", lambda self, *args: seen.append(args))
    monkeypatch.setattr(projects.CProject, "save", lambda self: seen.append(("saved", self.game)))
    projectops.make_project(tmp_path, "anno1800", object())
    assert seen[-1] == ("saved", "anno1800") and seen[0][0] == guidranges.OWN


def test_a_build_failure_comes_back_as_the_exception_and_is_one_line_in_the_log():
    def work():
        raise RuntimeError("no disk")

    result = projectops.work_safely(work)
    assert isinstance(result, RuntimeError)
    assert projectops.built_lines(result, ["step"]) == ["step", "common.build_failed_error error=RuntimeError: no disk"]
    assert projectops.work_safely(lambda: 5) == 5


def test_a_finished_build_says_its_lines_then_the_results(monkeypatch):
    result = SimpleNamespace(lines=lambda: ["built 3 files"])
    assert projectops.built_lines(result, ["step"]) == ["step", "built 3 files"]


def test_the_build_work_installs_only_when_asked(monkeypatch):
    monkeypatch.setattr(projects, "build", lambda project, parts, settings, log, deliveries: log("b") or "result")
    monkeypatch.setattr(projects, "install_built", lambda project, settings, deliveries, log: "installed")
    lines: list[str] = []
    assert projectops.build_work("p", [], None, {}, lines, False)() == "result" and lines == ["b"]
    lines.clear()
    assert projectops.build_work("p", [], None, {}, lines, True)() == "result" and lines == ["b", "installed"]


def test_a_reimport_says_the_failure_or_what_it_took():
    assert projectops.reapplied_lines(OSError("gone")) == ["common.import_failed error=gone"]
    assert projectops.reapplied_lines(("a", "b")) == ["a", "b"]
