"""The parts a project builds with (suite/project/buildparts.py) on a light install: a child Python in which the optional
libraries cannot be imported builds every app's files, or fails and names what is missing."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from annotoolbox.paths import REPO_ROOT
from annotoolbox.suite.project import buildparts, carriedpart, project

NO_QT = ("PySide6", "shiboken6")
LIGHT = (*NO_QT, "numpy", "scipy", "PIL", "moderngl")
# argv: the blocked packages (comma list), then the Toolbox's command
CHILD = """
import sys

BLOCKED = sys.argv[1].split(",")


class Block:
    def find_spec(self, name, path=None, target=None):
        top = name.split(".")[0]
        if top in BLOCKED:
            raise ModuleNotFoundError(f"No module named {top!r}", name=top)


sys.meta_path.insert(0, Block())
from annotoolbox.suite import cli

sys.exit(cli.run_group(sys.argv[2:]))
"""
APP_FILES = {
    "modinfo.json": json.dumps({"Anno": 8, "ModID": "light-mod", "Version": "1.0.0"}).encode(),
    "data/graphics/a.cfg": b"<Config>a</Config>",
    "data/ui/studio/generated/scene": b"phx scene",
    "data/sound/b.bnk": b"bank bytes",
    "data/effects/e.rdp": b"effect",
    "data/graphics/x.rdm": b"model",
}
ISLAND = "data/dlc01/islands/roman/roman_island_l_01.a7m"


def make_mod(root: Path, files: dict[str, bytes]) -> Path:
    for relative_path, data in files.items():
        (root / relative_path).parent.mkdir(parents=True, exist_ok=True)
        (root / relative_path).write_bytes(data)
    return root


def run_light(tmp_path: Path, blocked: tuple[str, ...], mod: Path) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
    command = ["mod", "import", str(mod), str(tmp_path / "proj"), "--verify", "--settings", str(tmp_path / "s.json")]
    return subprocess.run(
        [sys.executable, "-c", CHILD, ",".join(blocked), *command],
        capture_output=True,
        encoding="utf-8",
        env=env,
        timeout=120,
    )


def built(tmp_path: Path) -> Path:
    return tmp_path / "proj" / "build" / "light-mod"


@pytest.mark.slow
def test_without_qt_the_build_holds_every_file_the_import_gave_an_app(tmp_path):
    pytest.importorskip("numpy")  # the island part needs it: the light install builds without that part (below)
    mod = make_mod(tmp_path / "mod", {**APP_FILES, ISLAND: b"island bytes"})
    done = run_light(tmp_path, NO_QT, mod)
    assert done.returncode == 0, done.stdout + done.stderr
    assert carriedpart.compare_trees(mod, built(tmp_path)).identical


@pytest.mark.slow
def test_without_any_extra_the_parts_that_need_none_still_build(tmp_path):
    mod = make_mod(tmp_path / "mod", APP_FILES)
    done = run_light(tmp_path, LIGHT, mod)
    assert done.returncode == 0, done.stdout + done.stderr
    assert carriedpart.compare_trees(mod, built(tmp_path)).identical
    assert "was left out of the build" in done.stdout  # the summary names the parts that could not load


@pytest.mark.slow
def test_a_part_whose_library_is_missing_fails_the_build_and_is_named(tmp_path):
    mod = make_mod(tmp_path / "mod", {**APP_FILES, ISLAND: b"island bytes"})
    done = run_light(tmp_path, LIGHT, mod)
    assert done.returncode == 1, done.stdout + done.stderr
    error = [line for line in done.stderr.splitlines() if line.startswith("error:")]
    assert len(error) == 1 and "Islands" in error[0] and "numpy" in error[0] and '".[gui]"' in error[0], done.stderr
    assert "Traceback" not in done.stderr
    assert not built(tmp_path).exists()


def fail_to_load() -> project.SPart:
    raise ModuleNotFoundError("No module named 'numpy'", name="numpy")


def test_every_missing_part_with_work_is_named_at_once(tmp_path, monkeypatch):
    proj = project.CProject(tmp_path)
    for folder in ("sound-edits", "map-edits"):
        make_mod(tmp_path / folder, {"anno117/a.bin": b"x"})
    sources = tuple(buildparts._SSource(fail_to_load, source.title, source.folders) for source in buildparts.SOURCES)
    monkeypatch.setattr(buildparts, "SOURCES", sources)
    with pytest.raises(buildparts.CMissingExtra) as raised:
        buildparts.build_parts(proj)
    assert "Sound" in str(raised.value) and "Maps" in str(raised.value) and "Islands" not in str(raised.value)


def test_a_part_that_cannot_be_imported_and_has_no_work_is_left_out_and_said(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(buildparts, "SOURCES", (buildparts._SSource(fail_to_load, "sound.sound", ("sound-edits",)),))
    left_out: list[str] = []
    with caplog.at_level("WARNING", logger=buildparts.log.name):
        parts = buildparts.build_parts(project.CProject(tmp_path), left_out)
    assert [part.key for part in parts][:1] == [buildparts.carriedpart.PART.key]
    assert len(left_out) == 1 and "numpy" in left_out[0] and "Sound" in left_out[0]
    assert left_out[0] in caplog.text


def test_a_missing_module_of_the_package_is_not_taken_for_a_missing_library(tmp_path, monkeypatch):
    def broken() -> project.SPart:
        raise ModuleNotFoundError("gone", name="annotoolbox.gone")

    monkeypatch.setattr(buildparts, "SOURCES", (buildparts._SSource(broken, "sound.sound", ()),))
    with pytest.raises(ModuleNotFoundError):
        buildparts.build_parts(project.CProject(tmp_path))


def test_the_window_and_the_command_line_build_with_the_same_parts(tmp_path):
    pytest.importorskip("PySide6")
    from annotoolbox.suite.apps import apps

    merged = {old for app in apps.BUILTIN for old, _mode in app.aliases}  # the keys the Models app took over stay taken
    assert buildparts.BUILTIN_KEYS == {app.key for app in apps.BUILTIN} | merged
    keys = [part.key for part in apps.parts()]
    assert keys == [part.key for part in buildparts.build_parts(project.CProject(tmp_path))]
    assert next(part for part in apps.parts() if part.key == "assets").handover is not None
