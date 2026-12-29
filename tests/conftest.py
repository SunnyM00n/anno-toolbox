"""Synthetic extracted-2070 tree used by the tests."""

from __future__ import annotations

import functools
import itertools
import os
import shutil
import sys
import tempfile
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from tests import (
    childguard,
    hangguard,
    installdirs,
    memorygate,
    modalguard,
    nowindow,
    qtapp,
    qtcleanup,
    rootguard,
    stallguard,
)
from tests.ddsfiles import make_bc7_dds
from tests.models.feedbackfakes import BUILDING_CFG, DUMMIES, PLAY, UNIT_CFG, WALK, fc2070, item
from tests.sourcefakes import source_root  # noqa: F401  (a fixture every test may ask for)

import annotoolbox
from annotoolbox.infra import buildcache, ownswitches
from annotoolbox.sources.overlay import CSourceTree
from annotoolbox.suite import settings as suite_settings

# numpy's and scipy's own OpenBLAS each commit about 750 MB at import, one buffer per core; in every xdist worker that
# ran the machine out of commit (Errno 22, dead workers): one BLAS thread a test process (CONTRIBUTING "Parallel runs")
for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")
# every test runs in its own folder (``_no_files_in_the_repo_root``): a relative path entry would then import nothing
sys.path[:] = [os.path.abspath(entry) for entry in sys.path]
# the package is this checkout's (pyproject's ``pythonpath``); the venv's editable install names the main checkout's, so
# a test's subprocess (``sys.executable -m annotoolbox``) gets this checkout's through PYTHONPATH, and a package
# imported from anywhere else stops the run instead of testing the wrong tree
_OWN_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(_OWN_SRC.parent / "scripts"))  # the tests of a script import it by its name
if Path(annotoolbox.__file__).resolve().parents[1] != _OWN_SRC:
    raise pytest.UsageError(f"annotoolbox is imported from {annotoolbox.__file__}, not from {_OWN_SRC}")
if not os.environ.get("PYTHONPATH", "").startswith(str(_OWN_SRC)):
    os.environ["PYTHONPATH"] = os.pathsep.join(filter(None, [str(_OWN_SRC), os.environ.get("PYTHONPATH", "")]))


@pytest.fixture(scope="session", autouse=True)
def _children_die_with_the_run():
    """Every subprocess a test starts dies with the test process (Windows job object, tests/childguard.py); each
    xdist worker runs this too."""
    childguard.kill_children_with_me()


@pytest.fixture(scope="session", autouse=True)
def _shipped_catalogs_are_read_once():
    """``i18n.use`` reads and flattens the shipped English file (370 KB) twice a test, in ``_english_interface``: about
    9 ms of a 35 ms test. The shipped files do not change in a run, so each is read once a process and every caller
    gets a copy of its own. A test that points ``LANG_DIR`` elsewhere, replaces a reader, or has an override file of
    that language reads for real."""
    from annotoolbox.infra import i18n

    original, shipped = i18n.load_catalog, i18n.LANG_DIR
    readers = (i18n.read_file, i18n.read_path, i18n.read_override, i18n.flatten)
    remembered: dict[str, dict] = {}

    def load_catalog(code: str):
        untouched = (
            i18n.LANG_DIR == shipped and (i18n.read_file, i18n.read_path, i18n.read_override, i18n.flatten) == readers
        )
        if not untouched or (i18n.override_dir() / f"{code}.json").exists():
            return original(code)
        if code not in remembered:
            remembered[code] = original(code)
        return dict(remembered[code])

    patch = pytest.MonkeyPatch()
    patch.setattr(i18n, "load_catalog", load_catalog)
    yield
    patch.undo()


_INSTALL_LINES = pytest.StashKey[list[str]]()
# the build switches the in-game checklist says to set in the shell: the cache's own list
_SWITCHES = (*buildcache.CONTENT_SWITCHES, ownswitches.CORE_ENV)  # the core's marker is set by a build for its process


def pytest_addoption(parser):
    parser.addoption(
        "--installs",
        action="store_true",
        help="also run the tests on the installed games: fill the unset ANNO*_DIR variables from the games found "
        "(about an hour)",
    )


def pytest_report_header(config):
    return config.stash.get(_INSTALL_LINES, [])


_ROOT = Path(__file__).resolve().parents[1]
_RUN: dict[str, object] = {}  # the controller's run folder (scratch registries, data folder) and the registries' hashes


def _isolate_the_run() -> None:
    """What the run must not touch, set once before any import-time read: ``out/`` exists (a build script makes it, and
    the root guard would blame the test that ran then), the GUID registries are a copy (a read at import or from a
    session fixture never reaches ``data/guids``) and ``ANNO_LOCAL_DATA_DIR`` is the run's own, not the user's profile."""
    if _RUN:
        return
    (_ROOT / "out").mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="anno-tests-run-"))
    _RUN.update(folder=run, guids=rootguard.guid_digest(_ROOT))
    copy = run / "guids"  # the seed is the checkout's registries, whatever the shell names (the editor has none)
    copy.mkdir()
    for source in (_ROOT / "data" / "guids").glob("*.json"):
        shutil.copyfile(source, copy / source.name)
    os.environ["ANNO_GUID_REGISTRY_DIR"] = str(copy)
    os.environ["ANNO_LOCAL_DATA_DIR"] = str(run / "local-data")


def pytest_configure(config):
    """Qt runs offscreen for every test (``QT_QPA_PLATFORM``). A parallel run keeps the tests of one ``xdist_group`` on
    one worker: the views that open a whole island and the shader runs on the software rasteriser (``island_view``)
    slowed each other past their limit (docs/maintainers.md "Test children")."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # no test opens a window on the desktop
    nowindow.install()  # nor does a program a test starts: no console window, no focus change
    os.environ.pop("ANNO_EXTENSIONS_DIR", None)  # one's own extensions would add to the apps under test
    os.environ["ANNO_FLASHUI_INI"] = str(
        Path(tempfile.gettempdir()) / "anno-tests-no-flashui.ini"
    )  # the user's ini is never read
    for name in _SWITCHES:  # the default build is the one under test; a test of a switch sets it itself
        os.environ.pop(name, None)
    # an xdist worker inherits the variables the controller set
    if getattr(config.option, "installs", False) and not hasattr(config, "workerinput"):
        config.stash[_INSTALL_LINES] = installdirs.fill(os.environ, suite_settings.detect)
    config.addinivalue_line(
        "markers", "time_limit(seconds): the hang guard's limit for a slow test (tests/hangguard.py)"
    )
    config.addinivalue_line("markers", "real_process_list: the test reads the real process list (no stub)")
    if not hasattr(config, "workerinput"):  # the controller: its variables reach the workers it starts
        _isolate_the_run()
    stallguard.install(config)  # a parallel run that goes silent ends with a diagnosis
    if getattr(config.option, "dist", "no") == "load":
        config.option.dist = "loadgroup"
    # a worker reads the mode from the command line, which says "load": without this it names no group
    if getattr(config, "workerinput", {}).get("loadgroup"):
        config.option.loadgroup = True


def pytest_collection_modifyitems(items):
    """A test that skips for want of an installed game carries the ``installs`` marker, so ``-m 'not installs'``
    deselects it instead of listing a skip (the reason names the install)."""
    for test in items:
        if installdirs.is_install_test(test):
            test.add_marker(pytest.mark.installs)


@pytest.hookimpl(optionalhook=True)
def pytest_configure_node(node):
    """The controller tells each worker that the run schedules by group (called by pytest-xdist)."""
    node.workerinput["loadgroup"] = node.config.getvalue("dist") == "loadgroup"


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    """The windows the tests left open are deleted before the interpreter's shutdown, which aborts on them."""
    qtcleanup.release_windows()
    if hasattr(session.config, "workerinput"):
        return
    if not _RUN:
        return
    changed = rootguard.guid_changes(_ROOT, _RUN["guids"])  # type: ignore[arg-type]
    shutil.rmtree(str(_RUN["folder"]), ignore_errors=True)
    if changed:
        print(f"\nthe run changed {changed} under {_ROOT}/data/guids: revert them (git checkout)", file=sys.stderr)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


@pytest.fixture(autouse=True)
def _memory_gate():
    """A test waits for free commit when the machine has run short of it (tests/memorygate.py)."""
    memorygate.wait()


@pytest.fixture(autouse=True)
def _hang_guard(request):
    """A test that hangs ends the run with the stacks of every thread (tests/hangguard.py) instead of blocking it;
    ``@pytest.mark.time_limit(seconds)`` gives a slow one longer."""
    capture = request.config.pluginmanager.getplugin("capturemanager")
    marker = request.node.get_closest_marker("time_limit")
    limit = max(hangguard.seconds(), float(marker.args[0])) if marker else hangguard.seconds()
    disarm = hangguard.arm(request.node.nodeid, limit, capture.suspend_global_capture if capture else None)
    yield
    disarm()


@pytest.fixture(autouse=True)
def _no_modal_dialogs(monkeypatch):
    """A dialog that would wait for the user fails the test (tests/modalguard.py) instead of hanging the run."""
    calls = modalguard.arm(monkeypatch)
    yield
    assert not calls, f"the test reached modal dialogs: {calls}"


@pytest.fixture(autouse=True)
def _views_on_opengl(monkeypatch):
    """The windows a test opens draw with moderngl, as on a machine without Direct3D 12 (the app's default is
    Direct3D 12 where there is one): a test that wants a QRhi device names it."""
    import os

    if not os.environ.get("ANNO_RENDERER"):
        monkeypatch.setenv("ANNO_RENDERER", "gl")


@pytest.fixture(autouse=True)
def _no_real_game_link(monkeypatch):
    """A test never finds the session file of a game that really runs (under Documents) or its pipe: the link looks
    only in a folder the test names."""
    from annotoolbox.suite.link import linkprotocol

    read = linkprotocol.read_session
    monkeypatch.setattr(
        linkprotocol,
        "read_session",
        lambda user_dir=None, game=linkprotocol.DEFAULT_GAME, local_dir=None: (
            read(user_dir, game, local_dir) if user_dir else None
        ),
    )


_FOLDERS = itertools.count()
_RMTREE = shutil.rmtree  # a test that replaces shutil.rmtree must not change how its own folders are removed
_TEST_FOLDER = pytest.StashKey[Path]()  # the test's ``tmp_path``, removed with the test when it passed
_KEEP_FOLDER = pytest.StashKey[bool]()


@pytest.fixture
def _private_folder(tmp_path_factory) -> Iterator[Path]:
    """The one folder of a test that holds the folders below (a numbered folder of its own costs a millisecond or
    two, six times a test). It is not a numbered one: pytest's numbering lists the whole base folder, so a run's last
    tests paid five times what its first did (docs/maintainers.md "Tests"); the base folder is this process's own."""
    folder = tmp_path_factory.getbasetemp() / f"isolated-{next(_FOLDERS)}"
    folder.mkdir()
    yield folder
    _RMTREE(folder, ignore_errors=True)


def _subfolder(parent: Path, name: str) -> str:
    """The path of a folder of the test's own. It is not made: the code that writes there makes it (a mkdir a test,
    eight times, was about 9 ms of a 35 ms test); a test that needs it to exist makes it."""
    return str(parent / name)


@functools.cache
def _trees_registry() -> bytes | None:
    """The committed trees registry, read once a process (a copy a test is 14 ms of file-system and scanner work)."""
    committed = _ROOT / "data" / "guids" / "anno2070-trees.json"
    return committed.read_bytes() if committed.is_file() else None


@pytest.fixture(autouse=True)
def _no_repo_edits(monkeypatch):
    """No test writes an edit file into the checkout's own island-edits/ folder."""
    from annotoolbox.paths import REPO_ROOT

    try:
        from annotoolbox.islands import islandedits
    except ModuleNotFoundError as error:
        if error.name != "numpy":
            raise
        return  # the light install: the module cannot be imported, so no test can save through it

    guarded, save = (REPO_ROOT / "island-edits").resolve(), islandedits.save

    def guarded_save(path, edits):
        assert guarded not in Path(path).resolve().parents, f"a test would write {path} into the repo's island-edits/"
        return save(path, edits)

    monkeypatch.setattr(islandedits, "save", guarded_save)


@pytest.fixture(autouse=True)
def _no_files_in_the_repo_root(tmp_path, monkeypatch, request):
    """Every test runs with its own ``tmp_path`` as the current folder, so a path left relative never reaches the
    checkout; the test also fails when it leaves a file or folder in the checkout's top folder (``rootguard``)."""
    from annotoolbox.paths import REPO_ROOT

    request.node.stash[_TEST_FOLDER] = tmp_path
    monkeypatch.chdir(tmp_path)
    before, data_before = rootguard.snapshot(REPO_ROOT), rootguard.data_snapshot(REPO_ROOT)
    yield
    added = rootguard.left(REPO_ROOT, before)
    assert not added, f"the test left {added} in {REPO_ROOT}: delete them, and give every folder it names a tmp_path"
    changed = rootguard.data_changed(REPO_ROOT, data_before)
    assert not changed, f"the test changed {changed} under {REPO_ROOT}/data: a test writes into its tmp_path only"


@pytest.fixture(autouse=True)
def _suite_registries_are_restored():
    """The apps' link providers (``links``) and the live link's state and connectors (``livelink``) are process-wide:
    whatever a test provides or connects is gone for the next test."""
    from annotoolbox.suite.link import links, livelink

    providers = dict(links._g_providers)
    connectors, state = list(livelink._g_connectors), dict(livelink._g_state)
    yield
    links._g_providers.clear()
    links._g_providers.update(providers)
    livelink._g_connectors[:] = connectors
    livelink._g_state.clear()
    livelink._g_state.update(state)


@pytest.fixture(autouse=True)
def _extension_points_are_whole(monkeypatch):
    """The extension points (``suite.apps.features``) are loaded once per process by the first ask. A test that swaps
    ``_g_points`` and makes that first ask leaves the points empty and the flag set for every later test, so the
    package is loaded here before the test, and what a test registers or swaps is put back after it."""
    from annotoolbox.suite.apps import features

    features.extensions("")
    points = {name: dict(found) for name, found in features._g_points.items()}
    loaded, failure = list(features._g_loaded), list(features._g_failure)
    yield
    monkeypatch.undo()  # the test's own swaps first, so the restore below reaches the real objects
    features._g_points.clear()
    features._g_points.update(points)
    features._g_loaded[:] = loaded
    features._g_failure[:] = failure


@pytest.fixture(autouse=True)
def _no_game_search(monkeypatch):
    """A suite window in a test does not look for a running game (the live link's retry thread)."""
    monkeypatch.setenv("ANNO_LIVE_LINK", "0")


@pytest.fixture(autouse=True)
def _no_process_list(monkeypatch, request):
    """No test runs ``tasklist`` (half a second each, a Mods window asks every 5 s) or finds the game that runs on
    this machine: the mod manager's process lister and ``processes.process_names`` see no process unless the test hands
    them a lister of its own (``@pytest.mark.real_process_list`` keeps the real ``process_names``)."""
    from annotoolbox.infra import processes
    from annotoolbox.modmgr import gameguard

    monkeypatch.setattr(gameguard, "system_lister", set)
    if request.node.get_closest_marker("real_process_list") is None:
        monkeypatch.setattr(processes, "process_names", set)


@pytest.fixture(autouse=True)
def _private_build_cache(_private_folder, monkeypatch):
    """A test never reads or fills the user's build cache (buildcache.py), and starts with an empty one."""
    monkeypatch.setenv("ANNO2070_CACHE", _subfolder(_private_folder, "build-cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)


@pytest.fixture
def shared_shader_cache(request, tmp_path_factory, monkeypatch) -> Path:
    """A build cache the tests that ask for it share for the whole run (every worker): the game's shaders are compiled
    by the first of them, the others read the results. Without it each test starts cold and compiles them again."""
    base = tmp_path_factory.getbasetemp()
    folder = (base.parent if hasattr(request.config, "workerinput") else base) / "shared-shader-cache"
    folder.mkdir(exist_ok=True)
    monkeypatch.setenv("ANNO2070_CACHE", str(folder))
    return folder


@pytest.fixture(autouse=True)
def _shader_cleanup_search_ends_with_its_test(_private_build_cache):
    """The shell window's shader-cleanup search runs on a thread: one that ends late would find the entries of a later
    test's cache and open its question there (suite/shell/shadercleanup.py), so it is joined while this test's cache
    is still the one it reads."""
    yield
    for thread in threading.enumerate():
        if thread.name == "shader-cleanup":
            thread.join(30)


@pytest.fixture(autouse=True)
def _private_source_records(_private_folder, monkeypatch):
    """A test never reads or writes the user's records of the 117 files a build ships whole (mod/sourcedrift.py)."""
    monkeypatch.setenv("ANNO2070_SOURCE_RECORDS", _subfolder(_private_folder, "source-records"))


@pytest.fixture(autouse=True)
def _private_user_folders(_private_folder, monkeypatch):
    """On Linux the tool's data, settings and cache folders are the XDG ones (paths.py): a test never reads or writes
    the user's own; on Windows ``ANNO_LOCAL_DATA_DIR`` is the data folder (``paths.local_data_dir``), so the user's
    ``%LOCALAPPDATA%`` is never read or written (Qt's and the driver's own caches under it keep working). A test of
    the ``LOCALAPPDATA`` rule deletes that variable. The XDG variables are set on Windows too, as a test that makes
    ``os.name`` posix takes the XDG branch there."""
    for variable in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        monkeypatch.setenv(variable, _subfolder(_private_folder, variable.lower()))
    monkeypatch.setenv("ANNO_LOCAL_DATA_DIR", str(_private_folder / "local-data"))  # made by the code that writes


@pytest.fixture(autouse=True)
def _no_player_graphics_settings(monkeypatch):
    """The rendering quality never follows this machine's own Anno 117 graphics settings (``render.quality``)."""
    monkeypatch.setenv("ANNO_ENGINE_INI", "")


@pytest.fixture(autouse=True)
def _no_gpu_encoder(monkeypatch):
    """No test probes this machine's graphics card: BC7 is the CPU encoder's unless a test hands ``bc7gpu`` one."""
    monkeypatch.setenv("ANNO_BC7_GPU", "none")


@pytest.fixture(autouse=True)
def _private_game_backups(_private_folder, monkeypatch):
    """The copies of a game's own files an install keeps (othergames/gamebackups.py) go to a folder of the test's."""
    monkeypatch.setenv("ANNO_GAME_BACKUPS", _subfolder(_private_folder, "game-backups"))


@pytest.fixture(autouse=True)
def _no_language_override(_private_folder, monkeypatch):
    """The user's own language files (``i18n.override_dir``) are not read: a test sees the shipped languages only."""
    monkeypatch.setenv("ANNO_TOOLBOX_LANG_DIR", _subfolder(_private_folder, "lang-override"))


@pytest.fixture(autouse=True)
def _no_game_detection(monkeypatch):
    """The editor's settings look for installed games on the machine (registry, Steam, the drives) when a game
    folder is unset: a test finds none, whatever this computer has."""
    from annotoolbox.suite import settings

    monkeypatch.setattr(settings, "candidates", list)


@pytest.fixture(autouse=True)
def _english_interface(monkeypatch):
    """Every test starts and ends in English: the language is process-wide state, and loading settings selects it."""
    from annotoolbox.infra import i18n

    monkeypatch.delenv(i18n.ENV_VAR, raising=False)
    i18n.use("en")
    yield
    monkeypatch.undo()  # a test's patched os.name would make the override folder a PosixPath on Windows
    i18n.use("en")


@pytest.fixture
def bc7_dds():
    return make_bc7_dds


@pytest.fixture
def fake_bc7(monkeypatch):
    """``texturelayer.png_to_bc7`` without texconv: a BC7 header for the PNG's size with the format and mip count asked
    for, the calls recorded as ``(is_srgb, mip_count)``."""
    from annotoolbox.models.textures import texturelayer

    calls: list[tuple[bool, int]] = []

    def encode(
        src: Path,
        dst: Path,
        is_srgb: bool = False,
        should_use_cache: bool = True,
        mip_count: int = 0,
        is_srgb_input: bool = False,
        is_color: bool = False,
    ) -> Path:
        from PIL import Image

        with Image.open(src) as img:
            width, height = img.size
        calls.append((is_srgb, mip_count))
        assert is_srgb_input == is_srgb  # the PNG holds the stored values: no second gamma step
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(make_bc7_dds(width, height, mip_count or max(width, height).bit_length(), is_srgb))
        return dst

    def encode_pixels(px, is_srgb: bool = False, is_srgb_input: bool = False, mip_count: int = 0) -> bytes:
        height, width = px.shape[:2]
        calls.append((is_srgb, mip_count))
        assert is_srgb_input == is_srgb  # the pixels hold the stored values: no second gamma step
        return make_bc7_dds(width, height, mip_count or max(width, height).bit_length(), is_srgb)

    monkeypatch.setattr(texturelayer, "png_to_bc7", encode)
    monkeypatch.setattr(texturelayer, "rgba_to_bc7", encode_pixels)
    monkeypatch.setattr(
        texturelayer,
        "_encode",
        lambda px, is_srgb, is_srgb_input, mip_count, is_color=False: (
            encode_pixels(px, is_srgb, is_srgb_input, mip_count),
            True,
        ),
    )
    return calls


@pytest.fixture
def plenty_of_memory(monkeypatch):
    """The scheduler's memory gate sees 16 TB free, so what it admits does not depend on the machine running the test."""
    from annotoolbox.infra import processes

    monkeypatch.setattr(processes, "free_memory_gb", lambda: 16384.0)


OPTIONAL_PACKAGES = (
    "PySide6",
    "shiboken6",  # PySide6's binding layer: a module that imports it first fails on it, not on PySide6
    "moderngl",
    "numpy",
    "scipy",
    "PIL",
    "miniaudio",
    "etcpak",
    "lupa",
    "texture2ddecoder",
)


@pytest.hookimpl(wrapper=True)
def pytest_make_collect_report(collector):
    """A test file that cannot be imported because an optional package (the GUI libraries, numpy) is not installed
    is skipped with that reason, so the light install runs the tests it can."""
    report = yield
    if report.failed and isinstance(collector, pytest.Module):
        text = str(report.longrepr)
        missing = next((p for p in OPTIONAL_PACKAGES if f"No module named '{p}" in text), None)
        if missing:
            report.outcome = "skipped"
            report.longrepr = (str(collector.path), 0, f"Skipped: needs {missing} (an optional install)")
    return report


@pytest.hookimpl(wrapper=True)
def pytest_runtest_teardown(item, nextitem):
    """A passed test's ``tmp_path`` is removed once every fixture is finalized (some undo a ``chdir`` into it as they
    go): pytest numbers a new folder by listing the base folder, so thousands of kept ones made a test's setup five
    times slower by the end of a worker's run. A failed test's folder stays for the look at it."""
    try:
        return (yield)
    except BaseException:
        item.stash[_KEEP_FOLDER] = True
        raise
    finally:
        folder = item.stash.get(_TEST_FOLDER, None)
        if folder is not None and not item.stash.get(_KEEP_FOLDER, False):
            _RMTREE(folder, ignore_errors=True)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """A test that needs an optional package (imported where the code uses it) that is not installed is skipped with
    that reason, as a test file that cannot import one is. A skip for want of a game's install on a test without the
    ``installs`` marker fails: the detection missed it, so ``-m 'not installs'`` would run it and ``-m installs``
    never (tests/installdirs.py)."""
    report = yield
    if report.skipped and not item.get_closest_marker("installs") and not hasattr(report, "wasxfail"):
        reason = str(report.longrepr[2]) if isinstance(report.longrepr, tuple) else ""
        if installdirs.skip_names_an_install(reason):
            report.outcome = "failed"
            report.longrepr = f"skipped for want of an install, but the test lacks the installs marker: {reason}"
    if report.failed:
        item.stash[_KEEP_FOLDER] = True
    error = call.excinfo.value if call.excinfo is not None else None
    if isinstance(error, ModuleNotFoundError) and (error.name or "").split(".")[0] in OPTIONAL_PACKAGES:
        report.outcome = "skipped"
        report.longrepr = (str(item.path), item.location[1] or 0, f"Skipped: needs {error.name} (an optional install)")
    return report


@pytest.fixture(scope="module")
def qt():
    pytest.importorskip("PySide6")
    return qtapp.application()


@pytest.fixture(autouse=True)
def _collect_on_the_test_thread():
    """Where the cycle collector was handed to the GUI thread (a test with ``qt``), the test's own thread takes its
    steps between tests: no timer runs while a test does not process events."""
    yield
    background = sys.modules.get("annotoolbox.suite.background")
    if background is not None:
        background.collect_step()


@pytest.fixture
def fake_textures(monkeypatch):
    from annotoolbox.models.textures import texturelayer  # needs numpy

    def write(src, dst, is_srgb=False, is_color=False):
        assert not is_srgb  # BC7_UNORM, as 117's own particle maps (tests/models/textures/test_texture_formats.py)
        dst.parent.mkdir(parents=True, exist_ok=True)  # a model map's folder is not made by its caller
        dst.write_bytes(b"DDS ")

    monkeypatch.setattr(texturelayer, "convert_dds", write)
