"""The Fire movies as a UI source: what the tools take of 2205's interface, given by this package (Qt).

``make_source(make_page, games)`` is the registered ``SUiSource``: its ``drawing`` is ``firedraw``'s, its checks
``firechecks``'s; the page places the movie itself (``fireplace``). docs/ui/source-layers.md, "The source record".
"""

from __future__ import annotations

from collections.abc import Callable

from ..infra.i18n import N_
from ..uicore.windows import SWindowShape
from ..uimodel import sources
from ..uimodel.sources import SUiSource
from . import firechecks, firedraw


def make_source(make_page: Callable, games: tuple[str, ...] = ("anno2205",)) -> SUiSource:
    """The Fire source: 2205's UI movies, one page of their own (they hold their one game)."""
    return SUiSource(
        sources.FLASH, N_("ui.anno_2205"), N_("ui.anno_2205s_flash_interface_movies"), games, make_page,
        does_take_game=False, drawing=firedraw.drawing_of, shapes=(SWindowShape("movie"),),
        step_seconds=firedraw.EFFECTS.STEP_SECONDS, checks=firechecks.checks,
    )  # fmt: skip
