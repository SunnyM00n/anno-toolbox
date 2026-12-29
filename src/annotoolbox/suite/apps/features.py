"""The editor's optional parts: the one place that asks whether a module is there.

This edition carries no extensions, so no extension point (``extensions``) has anything registered and
the baseline hides what needs one.
"""

from __future__ import annotations

import importlib
import importlib.util
import logging
import threading
from typing import Any

from ...infra.i18n import N_

ROOT = __package__.rsplit(".", 2)[0]
log = logging.getLogger(__name__)

# The extension points (the shapes registered at each are in ``extspecs``; docs/editor-spinoff.md, "Extension points").
BUILDERS = "island_builders"  # an island build into a mod for another game: Rebuild, the From-other-games list
ISLAND_TABS = "island_tabs"  # a tab of the Islands panel beyond one per game
CHECKS = "island_checks"  # a check over the open island, with its result list and overlay
TOOLS = "tools"  # a window of its own (Tools menu, ribbon item)
GUIDS = "island_guids"  # stable ids for islands saved as new ones
MODEL_IMPORTS = "model_imports"  # models of another game made placeable on an island
FOREST_TABLES = "forest_tables"  # the numbered trees stored beside an island a build wrote
APPS = "suite_apps"  # an app of the Toolbox's window beyond the built-in ones (``extspecs.SAppSpec``)
ISLAND_CONVERSIONS = "island_ports"  # targets of "Port to region / game" beyond the generation
SAVE_EDITS = "save_edits"  # more values of a save the Saves app's Edit tab offers (``extspecs.SSaveEdit``)
CONVERSIONS = "conversions"  # more entries of the Converter app beyond its own (``extspecs.SConversion``)
MODEL_OPTIONS = "model_options"  # the --reskin option of the model commands (``extspecs.SModelOptions``)
CONVERTER_PAGES = "converter_pages"  # a page of the Converter app beside its entries (``extspecs.SConverterPage``)

UI_COMPARE = (
    "ui_compare"  # a panel of the UI editor that holds other values against the preview (``extspecs.SUiCompare``)
)
UI_CHECKS = "ui_checks"  # a check of the UI editor's Layout checks dock (``extspecs.SUiCheck``)
UI_RECIPES = "ui_recipes"  # the recipes the UI editor's start page offers (``extspecs.SUiRecipes``)
UI_SAVE_RULES = (
    "ui_save_rules"  # a rule over a new file made by a recipe, run when it is saved (``extspecs.SUiSaveRule``)
)
UI_CONTRACT = "ui_contract"  # what a scene's replacement must carry of the shipped scene (`extspecs.SUiContract`)
UI_GOALS = "ui_goals"  # the goal meter's reach and the table of replacements (``extspecs.SUiGoals``)
UI_QUIRKS = "ui_quirks"  # the old sources' quirk rows of the quirks lint (``extspecs.SUiQuirks``)
UI_ITEMS = "ui_items"  # the items of ours made before the editor kept manifests (`extspecs.SUiItems`)
UI_CONVERSIONS = "ui_conversions"  # a conversion of one UI source's screens into another's (``extspecs.SUiConversion``)
UI_WRITE_OPTIONS = "ui_write_options"  # the options of a write into a UI source's files (``extspecs.SUiWriteOptions``)
LINK_KINDS = "link_kinds"  # more kinds a game's welcome may list for the live link (a name each)
DEBUG_COMMANDS = "debug_commands"  # more commands of the debug palette for a game (``extspecs.SDebugCommands``)
MOD_PAGES = "mod_pages"  # a page of the Mods app beside its own (``extspecs.SModPage``)
TRIGGER_ALIASES = "trigger_aliases"  # another game's kinds for 117's trigger names: ``{name: ((code, text), ...)}``
MOD_LINTS = "mod_lints"  # a check of a whole mod folder run by every ``mod lint``: ``folder -> list of SFinding``
GUID_RANGES = (
    "guid_ranges"  # a GUID range whose assets count as a mod's own for rule S01 in any operation: ``(first, last)``,
    # or a ``guidrange.SBandTable`` (the range and its bands: rule G10 holds the mod's assets to them)
)
ASSET_BASE = "asset_base"  # the base values of an asset written from the ground up (``extspecs.SAssetBase``)
UI_CAPTURE = "ui_capture"  # a test round's record of the game's interface: ``(link, states) -> SReply``, files named

EXTENSIONS = ""

NOT_IN_EDITION = N_("common.not_available_edition")  # shown through tr()

_g_cache: dict[str, object | None] = {}
_g_points: dict[str, dict[str, Any]] = {}
_g_loaded: list[bool] = []
_g_failure: list[str] = []  # why the extension package did not load, if it did not
_LOADING = threading.RLock()  # re-entrant: an extension's ``register`` may ask a point


def has(name: str) -> bool:
    """Whether the module ``name`` (relative to the package) can be imported here."""
    if not name:
        return False
    if name not in _g_cache:
        try:
            _g_cache[name] = importlib.util.find_spec(f"{ROOT}.{name}") is not None
        except (ImportError, ValueError):
            _g_cache[name] = False
    return bool(_g_cache[name])


def module(name: str):
    """The module ``name`` (relative to the package), or None when this edition does not carry it."""
    if not has(name):
        return None
    try:
        return importlib.import_module(f"{ROOT}.{name}")
    except ModuleNotFoundError as exc:
        if exc.name and (exc.name == ROOT or exc.name.startswith(ROOT + ".")):
            _g_cache[name] = False
            return None
        raise


# A feature is a baseline that asks for what an extension adds (CONTRIBUTING, "Public editions"); an
# extension registers it from ``EXTENSIONS``, a package the public edition does not carry.


def register(point: str, name: str, value: object) -> None:
    """Add ``value`` under ``name`` to the extension point ``point`` (called from the ``EXTENSIONS`` package)."""
    _g_points.setdefault(point, {})[name] = value


def extension(point: str, name: str) -> Any:
    """What is registered at ``point`` under ``name``, or None (of the point's shape, ``extspecs``)."""
    return extensions(point).get(name)


def extensions(point: str) -> dict[str, Any]:
    """What is registered at ``point``, by name: empty in an edition without extensions. The first call loads
    the ``EXTENSIONS`` package, whose ``register()`` fills the points; a call from another thread meanwhile waits
    for it (the UI editor's checks ask from a worker). A value has the shape its point registers (``extspecs``),
    which the asking code knows and the checker does not."""
    with _LOADING:
        if not _g_loaded:
            _g_loaded.append(True)
            try:
                found = module(EXTENSIONS)
                if found is not None:
                    found.register()
            except ModuleNotFoundError as exc:
                if not exc.name or not (exc.name == ROOT or exc.name.startswith(ROOT + ".")):
                    raise  # a library that is not installed (a light install): the caller's own rule for that
                _record_failure(exc)
            except Exception as exc:
                _record_failure(exc)
    return dict(_g_points.get(point, {}))


def _record_failure(exc: Exception) -> None:
    """The apps and parts the extensions add are missing: said once here, named in a project build."""
    _g_failure.append(f"{type(exc).__name__}: {exc}")
    log.error("the extensions did not load: %s", _g_failure[-1], exc_info=exc)


def failure() -> str:
    """Why the extension package did not load ("" when it did, was not asked for yet, or this edition has none); what
    it registered before the failure stays registered. It does not load the package itself: a light install has no
    libraries for it, and a build that never asked for the apps it adds has not lost any."""
    return _g_failure[0] if _g_failure else ""
