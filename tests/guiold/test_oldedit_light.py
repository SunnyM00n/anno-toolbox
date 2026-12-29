"""The dialog edit's build part loads and answers in a light install (no numpy, no Qt): the project build asks every UI
part for work before it knows which libraries it needs, so the part's module may not import the old files' icon and
texture readers at the top."""

from __future__ import annotations

import subprocess
import sys

from annotoolbox.paths import REPO_ROOT

CHILD = """
import sys

BLOCKED = ("PySide6", "shiboken6", "numpy", "scipy", "PIL", "moderngl")


class Block:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in BLOCKED:
            raise ModuleNotFoundError(f"No module named {name!r}", name=name.split(".")[0])


sys.meta_path.insert(0, Block())
sys.path.insert(0, sys.argv[2])  # -I ignores PYTHONPATH; a tree that is not installed is found by its src folder
from pathlib import Path

from annotoolbox.guiold import staleedit
from annotoolbox.guiold.guiedit2070 import SGuiEdit, render_edit
from annotoolbox.suite.project.project import CProject
from annotoolbox.guiold import oldedit
from annotoolbox.uiengine import projectpart

folder = Path(sys.argv[1])
open_project = CProject(folder, game="anno2070")
assert not oldedit.has_work(open_project)
assert not projectpart.PART.has_work(open_project)
(folder / "gui-edits").mkdir()
(folder / "gui-edits" / "anno2070.json").write_text(render_edit(SGuiEdit()), encoding="utf-8")
assert not oldedit.has_work(open_project)  # an empty edit is no work
(folder / "gui-edits" / "anno2070.json").write_text("{", encoding="utf-8")
assert oldedit.has_work(open_project)  # one that does not read counts: the build says why it stops
print("light ok")
"""


def test_the_dialog_edit_part_answers_without_numpy_or_qt(tmp_path):
    env = {"PYTHONIOENCODING": "utf-8", "LOCALAPPDATA": str(tmp_path / "appdata")}  # the message catalog's folders
    args = [sys.executable, "-I", "-c", CHILD, str(tmp_path), str(REPO_ROOT / "src")]
    done = subprocess.run(args, capture_output=True, encoding="utf-8", env=env, check=False)
    assert done.returncode == 0, done.stderr
    assert "light ok" in done.stdout
