"""``islandkit/islandopen``: the opener is a class of its own that the application inherits, and opening a file read-only
(``islandfiles``) needs neither the application nor its jobs."""

import subprocess
import sys
from pathlib import Path

from annotoolbox.editor import editorapp, islandcatalogue
from annotoolbox.islandkit import islandopen


def test_the_application_is_its_catalogue_and_so_its_opener_and_defines_none_of_their_methods():
    assert issubclass(editorapp.CApp, islandopen.CIslandOpener)
    assert issubclass(editorapp.CApp, islandcatalogue.CIslandCatalogue)
    opening = {"open", "open_path", "open_blank", "open_blank117", "open_blank2070", "game_tree", "game117", "files"}
    assert opening <= set(vars(islandopen.CIslandOpener))
    assert not opening & set(vars(editorapp.CApp))


def test_the_catalogues_constants_are_the_openers():
    assert islandcatalogue.BUILDABLE is islandopen.BUILDABLE and islandcatalogue.POOLS is islandopen.POOLS
    assert islandcatalogue.NATIVE is islandopen.NATIVE
    assert set(islandopen.NATIVE) <= set(islandopen.BUILDABLE)


def test_opening_read_only_through_the_island_files_loads_no_application():
    code = (
        "import sys\n"
        "from annotoolbox.islandkit import islandfiles\n"
        "islandfiles.island_paths\n"
        "from annotoolbox.islandkit.islandopen import viewer_class\n"
        "assert 'annotoolbox.editor.editorapp' not in sys.modules\n"
    )
    src = str(Path(__file__).resolve().parents[2] / "src")
    ran = subprocess.run([sys.executable, "-c", code], env={"PYTHONPATH": src}, capture_output=True, text=True)
    assert ran.returncode == 0, ran.stderr


def test_the_editors_modules_import_in_a_fresh_process_in_any_order():
    code = (
        "import annotoolbox.islandkit.formats.a7m.edit117\n"
        "import annotoolbox.islandkit.islandopen\n"
        "import annotoolbox.editor.editorapp\n"
    )
    src = str(Path(__file__).resolve().parents[2] / "src")
    ran = subprocess.run([sys.executable, "-c", code], env={"PYTHONPATH": src}, capture_output=True, text=True)
    assert ran.returncode == 0, ran.stderr
