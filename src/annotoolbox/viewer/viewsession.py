"""What the viewer's window does with an open game, without a window: the tree and its folder index, the file a name
means, the facts of a file, the history of shown files and what is remembered in the settings.

``file_facts(tree, path)`` and ``with_index(tree)`` run on a worker; ``game_file(tree, name)`` is the path the game
loads; ``pushed_history`` and ``popped_history`` keep Back; ``remember_game`` and ``remember_file`` write the settings.
docs/apps/viewer.md has the user's guide.
"""

from __future__ import annotations

from ..exporting import banks
from ..infra import buildcache, keptservice, keptstore
from ..infra.i18n import number, tr, trn
from ..modelkit.filelist import KINDS, folder_index
from ..models import fileresolve
from ..models.cfg import configtree
from ..models.textures.textureinfo import describe
from ..sources import gameplace, gametree
from ..sources.overlay import normalize
from ..suite.background import long_lived

APP = "viewer"  # the key of its remembered state in the settings
HISTORY = 30  # files to go back through
# The browser's folder index of one game build (docs/build-cache.md "Format numbers": raise the number when
# ``filelist.folder_index`` returns another shape; an entry of another number is dropped and made again).
FOLDER_KIND = keptstore.register(
    keptstore.SKind("viewer-folder-index", 1, "install", False, "indexes", is_pickled=True)
)


def with_index(tree, game: str | None = None) -> tuple:
    """``(tree, its folder index)``, the work of the thread that opens a game: the browser's index of hundreds of
    thousands of paths takes about a second. ``game`` names a loose folder's game."""
    if game is not None:
        tree.m_game = game
    return tree, kept_folder_index(tree)


def _is_folder_index(found: object) -> bool:
    """Whether a kept value is a folder index: folders to (subfolder names, file names), the top one always there."""
    return (
        isinstance(found, dict)
        and "" in found
        and all(
            isinstance(row, tuple) and len(row) == 2 and isinstance(row[0], set) and isinstance(row[1], list)
            for row in found.values()
        )
    )


def kept_folder_index(tree) -> dict:
    """The tree's folder index, kept for its game build: read back while the paths are the same (about a second saved
    on 117), else made and kept. A tree with no stamp (nothing to key an entry by) is indexed each time."""
    place = gameplace.place_of_tree(tree)
    if place is None:
        return folder_index(tree.m_paths)
    inputs = buildcache.digest(len(tree.m_paths), *tree.m_paths)  # the paths decide: a mod laid over a game differs
    path, key = place.entry(FOLDER_KIND), place.key(inputs)
    found = keptservice.fetch(path, FOLDER_KIND, key, lambda: folder_index(tree.m_paths))
    if _is_folder_index(found):
        return found
    found = folder_index(tree.m_paths)  # an entry of another shape: made again and put over it
    keptstore.write(path, FOLDER_KIND, key, found)
    return found


def game_file(tree, name: str) -> str:
    """The file the game loads for a name an asset or a config writes: as it is, else by the rules of
    ``fileresolve`` (a texture's ``_0.dds``, a mesh's ``.rdm``; the name as a game path when nothing is there)."""
    return fileresolve.loaded_file(name, tree.exists, tree.m_game) or normalize(name, should_cut_studio_path=True)


def warmed_origins(tree) -> None:
    """Make the tree's archive tables (what the first ``origins`` call builds), kept out of the cycle collector."""
    with long_lived():
        tree.origins(tree.m_paths[0])


def file_facts(tree, path: str) -> list[tuple[str, str]]:
    """The rows of the properties panel for a file: where it is read from, its size and what its kind's reader says
    (a worker's job: it reads the whole file)."""
    data = tree.read(path)
    found = tree.origins(path)
    rows = [(tr("common.path"), path), (tr("viewer.read_from"), found[0] if found else "-")]
    rows += [(tr("viewer.also_overridden"), ", ".join(found[1:]))] if len(found) > 1 else []
    rows.append((tr("viewer.size"), trn("viewer.n_bytes", len(data), shown=number(len(data)))))
    if path.endswith(KINDS["Textures"]):
        rows += describe(data)
    elif path.endswith((".wem", ".wav")):
        try:
            rows += [(k, str(value)) for k, value in banks.wave_info(data).items()]
        except banks.CUnplayable as exc:
            rows.append((tr("viewer.format"), str(exc)))
    shared = configtree.shared_config(path) if path.endswith(".cfg") else ""
    if shared and tree.exists(shared):
        rows.append((tr("viewer.baked_copy"), tr("viewer.game_reads_one", path=shared)))
    return rows


def failed_facts(path: str, error: Exception) -> list[tuple[str, str]]:
    """The rows for a file the readers do not take: its path and the error, so the panel says why."""
    return [(tr("common.path"), path), (tr("viewer.format"), f"{type(error).__name__}: {error}")]


def open_error_text(key: str, error: Exception) -> str:
    """The status text for a game that did not open."""
    return tr("common.game_not_open_error", game=gametree.GAMES.get(key, key), error=error)


def pushed_history(history: list[str], current: str, path: str) -> list[str]:
    """The history with ``current`` added when the viewer moves on to another file (the newest ``HISTORY`` stay)."""
    if current and current != path:
        return [*history, current][-HISTORY:]
    return history


def popped_history(history: list[str]) -> tuple[str, list[str]]:
    """``(the file Back goes to, the history without it)``; ``("", history)`` when there is none."""
    if not history:
        return "", history
    return history[-1], history[:-1]


def remember_game(settings, key: str) -> None:
    """Keep the game opened last in the viewer's settings."""
    settings.apps.setdefault(APP, {})["game"] = key


def remember_file(settings, path: str) -> None:
    """Keep the file shown last in the viewer's settings."""
    settings.apps.setdefault(APP, {})["file"] = path
