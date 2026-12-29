"""A UI window gets its store of the preview defaults (``uiengine.previewdefaults``): the window's preview reads it, a
change lays the preview out again, and 117's assets add the choices off the window's thread.

``attach`` is the one entry; ``uiwindow.CUiWindow`` calls it when a game opens."""

from __future__ import annotations

from ..uiengine import projectpart
from ..uiengine.previewdefaults import CStore, SDefaults
from . import previewpanel, projectfiles


def drop_made(samples) -> None:
    """Forget the placeholders made under the old defaults (``viewmodels.CSamples``): they are made again."""
    for key in list(samples.m_generated):
        samples.set(key, None)


def attach(window, game: str) -> CStore:
    """Give a UI window (``uiwindow.CUiWindow``, a game just opened) its store: the preview reads its defaults, a
    change lays the preview out again with fresh placeholders; 117's assets add the choices off the window's thread
    (``window.preview_catalogue``, ``previewcatalogue``)."""
    project = window.project()
    store = CStore(window.settings.apps, game, projectpart.sidecar(project, game, "preview") if project else None)
    window.preview_store, window.preview_catalogue = store, None

    def changed(defaults: SDefaults) -> None:
        if window.m_ctx is None or getattr(window, "preview_store", None) is not store or store.only_play():
            return  # Play mode's choices: its controller drops what read them (``playmode``)
        window.m_ctx.m_defaults = defaults
        if window.m_pictures is not None:
            window.m_pictures.m_defaults = defaults
        drop_made(window.m_samples)
        window._redraw()

    store.m_listeners.append(changed)
    store.m_on_refused = lambda reason: projectfiles.tell_refused(window, ValueError(reason))
    if getattr(window, "play", None) is not None:
        window.play.store_opened(store)  # Play mode reads and writes its choices through it
    window.m_ctx.m_defaults = store.m_defaults
    if window.m_pictures is not None:
        window.m_pictures.m_defaults = store.m_defaults
    if game == "anno117":
        settings = window.settings  # read here: the job's thread touches no widget
        window.m_background.run(lambda: _catalogue(settings), lambda catalogue: _learned(window, store, catalogue))
    panel = getattr(window, "preview_panel", None)
    if panel is not None:
        previewpanel.open_game(window, store, is_loading=game == "anno117")  # its choices come with the catalogue
    return store


def _catalogue(settings):
    from ..gamedata.assets import assetgame
    from ..uiengine import previewcatalogue

    return previewcatalogue.read(assetgame.open_installed(settings, "anno117"), assetgame.interface_language())


def _learned(window, store: CStore, catalogue) -> None:
    """The catalogue read: kept on the window, and what it knows of pictures and colours given to the store."""
    if getattr(window, "preview_store", None) is not store:
        return
    panel = getattr(window, "preview_panel", None)
    if isinstance(catalogue, Exception):  # no 117 assets (no install folder or workspace set): the campaign's table
        if panel is not None:
            panel.set_catalogue(None)
        return
    window.preview_catalogue = catalogue
    store.learn(catalogue.defaults(SDefaults()))
    if panel is not None:
        panel.set_catalogue(catalogue)
