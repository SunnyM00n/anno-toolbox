"""The backdrop a scene asks for: its ``BackgroundController`` names a blur scene and a darken scene to put under it, and
a darken level. The preview places those scenes (the game's own ``blurscene`` and ``darkenscene``) and draws them under
the open scene; the level goes into the intensity of the darken scene's blocker widget, whose own bindings give how
dark each level is (Level1 and Level2 0.6, Level3 and Level4 0.9, None nothing: read from the game's file).

``CBackdrop.items(ctx, frame)`` is the entry (``with_items`` for a layout job): the draw items to put first. The first scene of the stack that asks
decides (one request for the whole screen), and the preview has one scene, so ``UnderThisScene`` and
``UnderLastScene`` give the same picture. docs/ui/117/world-effects.md "Scene level".
"""

from __future__ import annotations

from ..infra.i18n import tr
from . import layout, playinput, scenestack, scopeinfo
from .components import backgroundhint

STATES = ("Blur", "Darken")  # the state names whose scenes are the backdrop, bottom first (scene-stacks-117.tsv)
INTENSITY = "-Intensity"  # the custom property of the darken scene's blocker widget that takes the level


def first_request(hints: list) -> backgroundhint.SBackgroundHint | None:
    """The request that counts of a stack of scenes (their hints in list order): the first that asks for a backdrop."""
    return next((found for found in hints if found is not None and found.asks_for_backdrop), None)


def request_of(ctx, frame) -> backgroundhint.SBackgroundHint | None:
    """What the placed scene asks of its backdrop: its first ``BackgroundController`` (drawing order) that asks."""
    seen: set = set()
    hints = []
    for hit in frame.hits:
        if hit.trail in seen:
            continue
        seen.add(hit.trail)
        uid = playinput.comps(ctx, hit).get(backgroundhint.BACKGROUND_CONTROLLER_GUID)
        hints.append(backgroundhint.hint_of(hit, uid) if uid is not None else None)
    return first_request(hints)


def _targets(ctx, root: dict) -> list[tuple[str, int]]:
    """(instance GUID, property id) of each widget of a scene that has the intensity property."""
    out = []
    for element in scopeinfo.root_info(ctx, root).top.walk():
        placed = ctx.root(element.template) if element.kind == "container" and element.template else None
        for prop in scopeinfo.root_info(ctx, placed).props if placed is not None else ():
            if prop["name"] == INTENSITY:
                out.append((element.guid, int(prop["uid"])))
    return out


class CBackdrop:
    """The backdrop scenes of one window: their own layout contexts and the items of the last request. It places scenes,
    so it runs in the layout job (``with_items``), never on the window's thread."""

    def __init__(self) -> None:
        self.m_contexts: dict[str, layout.CContext] = {}
        self.m_kept: tuple[object, tuple, list] | None = (
            None  # (the files, what else the items were made for, the items)
        )
        self.m_states: dict | None = None

    def _scene_of(self, state: str) -> str:
        if self.m_states is None:
            try:
                self.m_states = scenestack.read()
            except scenestack.CStateTableError:
                self.m_states = {}
        found = self.m_states.get(state)
        return found.scene if found is not None else ""

    def _context(self, key: str, ctx) -> layout.CContext:
        """The context a backdrop scene is placed in: the window's files, language and window, nothing of its samples."""
        own = self.m_contexts.get(key)
        if own is None or own.m_files is not ctx.m_files:
            own = self.m_contexts[key] = layout.CContext(ctx.m_files, m_measure=ctx.m_measure, m_fonts=ctx.m_fonts)
        for name in ("m_language", "m_window_aspect", "m_window_height_px", "m_ui_scaling", "m_defaults"):
            setattr(own, name, getattr(ctx, name))
        return own

    def _place(self, ctx, key: str, level: int) -> list:
        """The items of the scene ``key`` with the darken ``level`` put into its blocker (nothing for a scene the game
        does not have)."""
        root = ctx.m_files.root(key)
        if root is None:
            return []
        own = self._context(key, ctx)
        own.m_live_values = {guid: {(uid,): backgroundhint.level_entry(level)} for guid, uid in _targets(own, root)}
        return layout.place(key, root, own).items

    def items(self, ctx, frame) -> list:
        """The draw items the scene's request puts under it (the blur scene's, then the darken scene's); none where it
        asks for none or the game has no such scene."""
        if frame is None or ctx is None:
            return []
        found = request_of(ctx, frame)
        if found is None:
            return []
        wanted = (found, ctx.m_language, ctx.m_window_aspect, ctx.m_window_height_px, ctx.m_ui_scaling)
        # the files object itself is kept and compared with ``is``: an id is reused once its object is gone
        if self.m_kept is not None and self.m_kept[0] is ctx.m_files and self.m_kept[1] == wanted:
            return self.m_kept[2]
        out: list = []
        for state, position in zip(STATES, (found.blur_position, found.darken_position), strict=True):
            key = self._scene_of(state)
            if position == "Invalid" or not key:
                continue
            try:
                out += self._place(ctx, key, found.darken_level)
            except Exception as error:  # pattern: ok (layout boundary)
                # the open scene still shows without its backdrop; the failure is asked again, so its note comes again
                frame.notes.append(tr("ui.backdrop_failed", scene=key, kind=type(error).__name__, error=error))
                return out
        self.m_kept = (ctx.m_files, wanted, out)
        return out


def with_items(shown: CBackdrop, ctx, frame):
    """``(frame, backdrop items)``: the result of a layout job, so the window's thread only shows what was made."""
    return frame, shown.items(ctx, frame)
