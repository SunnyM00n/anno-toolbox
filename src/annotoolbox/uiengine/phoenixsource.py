"""The Phoenix files as a UI source: what the editor's shell asks of the source it shows, given by 117's engine.

``make_source(make_page, games)`` is the registered ``SUiSource`` (drawing, window shapes, step of a moving effect,
backdrop, layout checks); ``registered()`` is the one in the registry, or the same without a page where the composition
has not registered it (a window made alone). docs/ui/source-layers.md, "The source record".
"""

from __future__ import annotations

from collections.abc import Callable

from ..infra.i18n import N_, tr
from ..uicore.framerules import SFrameFinding
from ..uicore.interfaces import SDrawing
from ..uimodel import sources
from ..uimodel.sources import SUiSource
from . import backdrop, crossrefs, effects, elements, framecheck, loaders, playinput, windowshapes

LOADER_TEXT = {True: N_("ui.layout_checks_loader_unclassed"), False: N_("ui.layout_checks_loader_duplicate")}


def loader_findings(ctx, root: dict) -> list[SFrameFinding]:
    """The open file as an object loader: a child with no game object class, a second child of one class (the game
    builds none, or one of them: ``loaders``)."""
    if loaders.loader_kind(ctx, root) != "object":
        return []
    return [
        SFrameFinding("loader", tr(LOADER_TEXT[problem.is_unclassed], child=problem.child), ("loader", problem.child))
        for problem in loaders.object_loader_problems(elements.tree(root).children)
    ]


def frame_checks(ctx, files, key: str, frame, root: dict | None = None) -> list[SFrameFinding]:
    """The layout's own checks of a placed file: texts past their box, pictures past the frame, pieces over each other,
    and what the preview computed otherwise (``framecheck``); then what the open file's bindings and properties lead
    to in the files around it (``crossrefs``)."""
    found = framecheck.frame_findings(ctx, frame) + framecheck.overlap_findings(files, key, frame)
    found += framecheck.recorded_findings(ctx, files, key, frame)
    if root:
        found += loader_findings(files, root)
    if root is not None and files is not None:
        found += [SFrameFinding("reference", issue.text()) for issue in crossrefs.check(root, files.root)]
    return found


def make_source(make_page: Callable, games: tuple[str, ...], drawing: SDrawing) -> SUiSource:
    """The Phoenix source: 117's, 1800's, 1404's and 1701's interface files, drawn by ``drawing`` (the shell's
    ``phoenixdraw.DRAWING``)."""
    return SUiSource(
        sources.PHOENIX, N_("ui.anno_117_1800_1404_1701"), N_("ui.interface_files_anno_117_1800"), games, make_page,
        setting="game", drawing=drawing, shapes=windowshapes.SHAPES, step_seconds=effects.STEP_SECONDS,
        apply_shape=windowshapes.apply, view_values=windowshapes.view_values, make_backdrop=backdrop.CBackdrop, checks=frame_checks, hits=playinput.under,
    )  # fmt: skip
